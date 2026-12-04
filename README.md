# AirWatch – AI-Based Air Quality Analysis and Management System

AirWatch is a web-based air-quality monitoring and analysis platform that presents air pollution information from monitoring stations in India. It combines CPCB station records from the Government of India's data.gov.in API, weather information from Open-Meteo, and machine-learning models to estimate missing PM2.5 and PM10 values.

The application provides station-level air-quality information, pollutant analysis, interactive maps, historical visualizations, weather information, forecasts, and health guidance.

> **Important:** AQI values calculated from pollutant concentrations by this application are estimates. They should not be interpreted as official CPCB AQI measurements unless an official AQI value is explicitly supplied by the data source. Forecasts and generated historical visualizations are application estimates, not official predictions or measurements.

## Features

- **Air-quality dashboard:** View station-level air-quality information and pollutant readings.
- **CPCB data integration:** Retrieve monitoring-station records from the data.gov.in CPCB resource.
- **Machine-learning estimation:** Use Random Forest regression models to estimate missing PM2.5 and PM10 values from other pollutant measurements.
- **Pollutant analysis:** Review supported pollutant values, sub-indices, and the dominant pollutant contribution.
- **Interactive station map:** Explore monitoring stations using React Leaflet and map tiles.
- **Analytics:** View historical AQI trends and pollutant visualizations.
- **Weather information:** Retrieve current weather conditions from Open-Meteo.
- **Forecast interface:** View the application's seven-day estimated AQI and weather forecast.
- **Health guidance:** Display general and sensitive-group guidance based on the displayed AQI category.
- **Settings:** Configure available display, map, prediction, and data preferences.
- **Responsive interface:** React-based dashboard interface for different screen sizes.

## Technology Stack

### Frontend

- React 19
- Vite
- JavaScript (ES Modules)
- Recharts
- React Leaflet
- Leaflet
- Lucide React
- React Loading Skeleton

### Backend

- Python
- Flask
- Flask-CORS
- Gunicorn
- Pandas
- NumPy
- Scikit-learn
- Joblib
- Requests

### Data Sources and Services

- **CPCB / data.gov.in:** Air-quality monitoring-station records.
- **Open-Meteo:** Weather and forecast data.
- **OpenStreetMap:** Map tiles displayed through the Leaflet map interface.

## Project Structure

```text
AirWatch_2/
├── api/
│   └── cpcb-records.js       # Serverless CPCB API proxy
├── backend/
│   ├── app.py                # Flask application and API endpoints
│   ├── aqi_training.csv      # ML training dataset
│   ├── create_training_data.py
│   ├── train.py              # Trains PM2.5 and PM10 models
│   ├── pm25_model.pkl        # Trained PM2.5 model
│   ├── pm10_model.pkl        # Trained PM10 model
│   ├── requirements.txt      # Python dependencies
│   └── Procfile              # Backend start command
├── public/
│   ├── favicon.svg
│   └── icons.svg
├── src/
│   ├── assets/
│   ├── App.jsx               # Main application and dashboard
│   ├── App.css
│   ├── index.css
│   └── main.jsx              # React entry point
├── index.html
├── package.json
├── vite.config.js
├── render.yaml               # Render backend configuration
├── vercel.json               # Vercel configuration
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

Install the following:

- Node.js and npm
- Python 3.10 or later
- pip
- Git
- A data.gov.in API key for CPCB data access

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
cd AirWatch_2
```

Replace the repository URL with your GitHub repository URL.

### 2. Install frontend dependencies

From the project root:

```bash
npm install
```

### 3. Configure the backend environment

Create a `.env` file in the project root:

```env
DATA_GOV_API_KEY=your_data_gov_api_key
```

The Vite development middleware reads this key and the CPCB proxy uses it on the server side. Keep the key private. Do not commit `.env` to GitHub.

### 4. Install backend dependencies

Open a second terminal in the project root:

```bash
cd backend
```

Create a virtual environment:

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

### 5. Start the Flask backend

From the `backend` directory:

```bash
python app.py
```

The Flask API will be available at:

```text
http://127.0.0.1:5000
```

### 6. Start the React frontend

Open another terminal in the project root:

```bash
npm run dev
```

Open the local URL printed by Vite, usually:

```text
http://localhost:5173
```

The Vite configuration includes a development middleware for `/api/cpcb-records`, which uses the server-side `DATA_GOV_API_KEY`.

## Machine Learning Models

AirWatch includes two trained Random Forest regression models:

- `pm25_model.pkl` – estimates PM2.5.
- `pm10_model.pkl` – estimates PM10.

The models use these pollutant features:

- NO2
- SO2
- CO
- O3
- NH3

The training dataset is `backend/aqi_training.csv`.

### Retrain the models

If you want to regenerate the training dataset, first review and configure the API-key handling in `backend/create_training_data.py`. Then, from the backend directory, run:

```bash
python create_training_data.py
python train.py
```

The training script splits the available data into training and test sets, trains Random Forest regressors, prints Mean Absolute Error (MAE), and saves the model files.

The existing `.pkl` model files can be used without retraining.

## Backend API Endpoints

The Flask backend currently defines the following endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Backend service status and endpoint list |
| GET | `/health` | Health check |
| POST | `/predict-pm` | Predict PM2.5 and PM10 from pollutant inputs |
| GET | `/cpcb-records` | Proxy CPCB/data.gov.in station records |
| GET | `/nearest-city` | Find the nearest city among the configured cities |
| POST | `/analyze-pollutants` | Analyze pollutant readings and sub-indices |

### Example: Predict PM2.5 and PM10

**Request**

```http
POST /predict-pm
Content-Type: application/json
```

```json
{
  "NO2": 20,
  "SO2": 10,
  "CO": 1,
  "O3": 30,
  "NH3": 5
}
```

**Response format**

```json
{
  "PM25": 42,
  "PM10": 75
}
```

The values above are illustrative response values, not a guaranteed model output.

### Example: Analyze pollutants

**Request**

```http
POST /analyze-pollutants
Content-Type: application/json
```

```json
{
  "pollutants": {
    "PM25": 42,
    "PM10": 75,
    "NO2": 18,
    "SO2": 10,
    "CO": 1,
    "O3": 30,
    "NH3": 5
  }
}
```

The endpoint returns the observed pollutant values, supported sub-index information, missing-value information, and dominant pollutant analysis where available.

### Example: Find the nearest configured city

```http
GET /nearest-city?lat=17.3850&lon=78.4867
```

The endpoint compares the supplied coordinates with the cities configured in the backend (Delhi, Mumbai, and Bengaluru).

## Environment Variables

| Variable | Used by | Description |
|---|---|---|
| `DATA_GOV_API_KEY` | Backend / Vite development middleware | Private data.gov.in API key |
| `VITE_DATA_GOV_API_KEY` | Frontend (optional) | Allows the browser to call data.gov.in directly |
| `VITE_CPCB_API_URL` | Frontend (optional) | Overrides the CPCB proxy URL; defaults to `/api/cpcb-records` |

For local development, use `DATA_GOV_API_KEY` in the root `.env` file and leave `VITE_DATA_GOV_API_KEY` unset. This keeps the API key out of browser-delivered frontend code.

For a separately deployed frontend and backend, set `VITE_CPCB_API_URL` to the backend proxy endpoint, for example:

```env
VITE_CPCB_API_URL=https://YOUR-BACKEND.onrender.com/cpcb-records
```

Set `DATA_GOV_API_KEY` in the backend hosting provider's environment settings. Do not put private API keys in frontend environment variables or commit them to source control.

## Deployment

The repository includes configuration for deploying the frontend and backend separately.

### Backend – Render

The `render.yaml` file configures a Python web service with:

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`

Add the following environment variable in the Render dashboard:

```env
DATA_GOV_API_KEY=your_data_gov_api_key
```

After deployment, copy the Render service URL.

### Frontend – Vercel

The repository includes `vercel.json` and the `api/cpcb-records.js` serverless proxy.

For a Vercel deployment using the included proxy, configure this environment variable in Vercel:

```env
DATA_GOV_API_KEY=your_data_gov_api_key
```

If the frontend uses the separately deployed Render proxy instead, configure:

```env
VITE_CPCB_API_URL=https://YOUR-BACKEND.onrender.com/cpcb-records
```

Choose the proxy configuration that matches your deployment. Do not expose a private API key through a `VITE_` variable.

## Useful Commands

Run the frontend development server:

```bash
npm run dev
```

Build the frontend for production:

```bash
npm run build
```

Preview the production build locally:

```bash
npm run preview
```

Run ESLint:

```bash
npm run lint
```

Run the Flask backend (from `backend/` with its virtual environment activated):

```bash
python app.py
```

## Security Notes

- Never commit `.env` files, API keys, passwords, or other credentials.
- Keep the data.gov.in API key on the server side.
- Review files before pushing the project to a public GitHub repository.
- If a key has been committed or shared publicly, revoke or rotate it and replace it with a new environment variable.
- Do not commit `node_modules/`, virtual environments, or generated cache files.

## Limitations and Notes

- Live station data depends on the availability and response format of the data.gov.in service.
- Weather information depends on the Open-Meteo service.
- PM2.5 and PM10 values produced by the models are estimates, not direct measurements.
- AQI values calculated from pollutant concentrations are application estimates and may differ from official CPCB AQI values.
- The nearest-city endpoint currently compares coordinates against three configured cities only.
- The forecast and historical visualization logic includes generated estimates; these should not be presented as official measured records.

## Contributing

Contributions and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes.
4. Commit your changes.
5. Open a pull request describing the changes.

## License

No license file was present in the supplied project folder. Add a `LICENSE` file and specify the license terms before presenting this repository as open source.
