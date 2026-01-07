import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib

# Define the feature order exactly as expected
feature_order = [
    'Gender', 'Married', 'Dependents', 'Education', 'Self_Employed', 
    'ApplicantIncome', 'CoapplicantIncome', 'LoanAmount', 
    'Loan_Amount_Term', 'Credit_History', 'Property_Area'
]

# Create dummy training data
num_samples = 100
data = {
    'Gender': np.random.randint(0, 2, num_samples),
    'Married': np.random.randint(0, 2, num_samples),
    'Dependents': np.random.randint(0, 5, num_samples),
    'Education': np.random.randint(0, 2, num_samples),
    'Self_Employed': np.random.randint(0, 2, num_samples),
    'ApplicantIncome': np.random.uniform(2000, 10000, num_samples),
    'CoapplicantIncome': np.random.uniform(0, 5000, num_samples),
    'LoanAmount': np.random.uniform(50, 500, num_samples),
    'Loan_Amount_Term': np.random.choice([360, 180, 480], num_samples),
    'Credit_History': np.random.randint(0, 2, num_samples),
    'Property_Area': np.random.randint(0, 3, num_samples),
}

df = pd.DataFrame(data)
df = df[feature_order]

# Create target variable
y = np.random.randint(0, 2, num_samples)

# Train scaler
num_cols = ['ApplicantIncome', 'CoapplicantIncome', 'LoanAmount', 'Loan_Amount_Term']
scaler = StandardScaler()
# We only scale the numeric columns, but the scaler in the main app expects to transform just those columns.
# However, `scaler.fit` usually expects the data it sees during training. 
# The main app does: df_input[num_cols] = scaler.transform(df_input[num_cols])
# So we should fit on just those columns.
scaler.fit(df[num_cols])

# Transform data for model training
df[num_cols] = scaler.transform(df[num_cols])

# Train model
model = RandomForestClassifier(n_estimators=10, random_state=42)
model.fit(df, y)

# Save
joblib.dump(model, 'loan_status_predictor.pkl')
joblib.dump(scaler, 'vector.pkl')

print("Dummy model and scaler created.")
