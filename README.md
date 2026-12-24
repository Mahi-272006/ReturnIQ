
## Run with Docker
Put the model files in ml/artifacts, create a .env file containing DB_PASSWORD=your_password, then run `docker compose up --build` and open http://localhost:8080.

## Calibration
Predicted probabilities matched validation return rates closely. On the later test set they ran slightly high, by about 2 to 3 percentage points in the middle range.
