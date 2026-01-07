# Loan Status Prediction App

## Setup

I have set up the Backend and Frontend for you.

### Backend (`d:\main\backend`)
1.  **Dependencies**: I installed `fastapi`, `uvicorn`, `pandas`, `shap`, `scikit-learn`, `joblib`.
2.  **Model**: Since the original `.pkl` files were missing, I created a **Dummy Model** (`create_dummy_model.py`) to ensure the app works. The predictions are based on random logic from this dummy model.
    -   To use your real model, replace `loan_status_predictor.pkl` and `vector.pkl` in the `backend` folder.
3.  **Running**: The backend server is currently running. If you need to restart it:
    ```bash
    cd backend
    uvicorn main:app --reload
    ```

### Frontend (`d:\main`)
1.  **UI**: I updated `app.js` to include the full Loan Application form (Gender, Income, Loan Amount, etc.).
2.  **Connection**: The frontend sends data to `http://localhost:8000/predict` and displays the Result and SHAP explanation.
3.  **Styles**: Updated `styles.css` to support the new form elements.

## Usage
Simply open `index.html` in your browser (via Live Server or file) and the form should appear. Fill it out and click "Predict Status".
