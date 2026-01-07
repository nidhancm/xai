from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import joblib
import pandas as pd
import numpy as np
import shap

# Load Model and Scaler
# Ensure these files exist or the app will crash on startup
try:
    model = joblib.load('loan_status_predictor.pkl')
    scaler = joblib.load('vector.pkl')
    # Initialize SHAP Explainer
    # We use TreeExplainer because your model is a Random Forest/Tree-based model
    # check_additivity=False allows it to run without the original training data
    explainer = shap.TreeExplainer(model)
except Exception as e:
    print(f"Warning: Could not load model/scaler: {e}")
    model = None
    scaler = None
    explainer = None

app = FastAPI()

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# --- 1. Define Mappings (Encoding Logic) ---
# This ensures your API handles the conversion, not the frontend.
ENCODING_MAP = {
    'Gender': {'Male': 1, 'Female': 0},
    'Married': {'Yes': 1, 'No': 0},
    'Dependents': {'0': 0, '1': 1, '2': 2, '3+': 4}, # Note: '3+' mapped to 4 based on your notebook
    'Education': {'Graduate': 1, 'Not Graduate': 0},
    'Self_Employed': {'Yes': 1, 'No': 0},
    'Property_Area': {'Rural': 0, 'Semiurban': 2, 'Urban': 1},
    'Credit_History': {1.0: 1.0, 0.0: 0.0} # Keep as float, but validate
}

# --- 2. Better Pydantic Model ---
# Accept strings for categorical fields to make the API user-friendly
class LoanApplication(BaseModel):
    Gender: str
    Married: str
    Dependents: str
    Education: str
    Self_Employed: str
    ApplicantIncome: float
    CoapplicantIncome: float
    LoanAmount: float
    Loan_Amount_Term: float
    Credit_History: float
    Property_Area: str

@app.post("/predict")
async def predict_loan_status(application: LoanApplication):
    if not model or not scaler:
        raise HTTPException(status_code=500, detail="Model or Scaler not loaded. Please check server logs.")

    try:
        data = application.dict()
        
        # --- 3. Preprocessing (Encoding) ---
        # Convert strings to numbers using our map
        encoded_input = {}
        
        # Manually map categorical columns
        for col, mapping in ENCODING_MAP.items():
            if col in data:
                val = data[col]
                # specific handling for Credit_History since it's float in input
                if col == 'Credit_History':
                    encoded_input[col] = val
                else:
                    if val not in mapping:
                        raise HTTPException(status_code=400, detail=f"Invalid value '{val}' for field '{col}'")
                    encoded_input[col] = mapping[val]

        # Add the numeric columns directly
        encoded_input['ApplicantIncome'] = data['ApplicantIncome']
        encoded_input['CoapplicantIncome'] = data['CoapplicantIncome']
        encoded_input['LoanAmount'] = data['LoanAmount']
        encoded_input['Loan_Amount_Term'] = data['Loan_Amount_Term']

        # Convert to DataFrame with correct column order
        # CRITICAL: The order must match exactly what the model was trained on
        feature_order = [
            'Gender', 'Married', 'Dependents', 'Education', 'Self_Employed', 
            'ApplicantIncome', 'CoapplicantIncome', 'LoanAmount', 
            'Loan_Amount_Term', 'Credit_History', 'Property_Area'
        ]
        
        df_input = pd.DataFrame([encoded_input], columns=feature_order)

        # --- 4. Scaling ---
        num_cols = ['ApplicantIncome', 'CoapplicantIncome', 'LoanAmount', 'Loan_Amount_Term']
        df_input[num_cols] = scaler.transform(df_input[num_cols])

        # --- 5. Prediction ---
        prediction = model.predict(df_input)[0]
        probability = model.predict_proba(df_input)[0][1] # Probability of "Approved"

       # --- 6. Explainability (SHAP) ---
        # Calculate SHAP values for this specific instance
        shap_values = explainer.shap_values(df_input)
        
        # SAFETY BLOCK: Handle different SHAP return types (List vs Array vs 3D Array)
        # We need a 1D array of simple numbers (shape: (n_features,))
        
        if isinstance(shap_values, list):
            # Case 1: List of arrays (one per class). e.g., [Class0_Array, Class1_Array]
            # We take Class 1 (Approved) and the 0th row (our single prediction)
            instance_shap = shap_values[1][0]
            
        elif len(np.shape(shap_values)) == 3:
            # Case 2: 3D Array (Samples, Features, Classes)
            # We take 0th sample, all features, Class 1
            instance_shap = shap_values[0, :, 1]
            
        elif len(np.shape(shap_values)) == 2:
            # Case 3: 2D Array (Samples, Features) - usually for binary logic
            # We take 0th sample
            instance_shap = shap_values[0]
            
        else:
            # Fallback (should normally not happen)
            instance_shap = shap_values[0]

        # Match feature names with their impact values
        # instance_shap is now guaranteed to be a flat list of numbers
        feature_names = df_input.columns
        forces = dict(zip(feature_names, instance_shap))

        # Sort features by absolute impact (magnitude)
        sorted_factors = sorted(forces.items(), key=lambda x: abs(x[1]), reverse=True)

        # Get top 3 factors
        top_factors = []
        for feature_name, impact_score in sorted_factors[:3]:
            # Convert numpy float to standard python float for JSON serialization
            score = float(impact_score)
            direction = "Positive" if score > 0 else "Negative"
            top_factors.append({
                "feature": feature_name,
                "impact_direction": direction,
                "impact_score": round(score, 4)
            })

        # --- 7. Final Response ---
        return {
            "loan_status": "Approved" if prediction == 1 else "Not Approved",
            "confidence_score": f"{probability * 100:.2f}%",
            "explanation": {
                "summary": "Key factors influencing this decision",
                "top_factors": top_factors
            }
        }

    except Exception as e:
        # Catch unexpected errors (like scaler mismatch)
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
