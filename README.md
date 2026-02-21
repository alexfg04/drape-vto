# Virtual Try-On API with Vertex AI

Backend API per prova virtuale abbigliamento usando Google Vertex AI.

## Requisiti

- Python 3.9+
- Account Google Cloud con fatturazione attiva
- Progetto GCP con Vertex AI API abilitata

## Setup

### 1. Configurazione Google Cloud

1. Crea un account su [Google Cloud Console](https://console.cloud.google.com)
2. Crea un nuovo progetto e annota il **Project ID**
3. Attiva la fatturazione (hai $300 di credito gratis per 90 giorni)
4. Abilita l'API Vertex AI:
   ```bash
   gcloud services enable aiplatform.googleapis.com --project=YOUR_PROJECT_ID
   ```

### 2. Autenticazione

#### Metodo A: Application Default Credentials (locale)

```bash
# Installa gcloud CLI se non lo hai
# https://cloud.google.com/sdk/docs/install

# Autenticati
gcloud auth application-default login

# Imposta il progetto
gcloud config set project YOUR_PROJECT_ID
```

#### Metodo B: Service Account (produzione)

1. Crea un Service Account in GCP Console → IAM & Admin → Service Accounts
2. Assegna il ruolo "Vertex AI User"
3. Crea e scarica la chiave JSON
4. Imposta la variabile d'ambiente:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account-key.json"
   ```

### 3. Installazione

```bash
# Clona il repository
git clone <repository-url>
cd virtual-try-on-backend

# Crea ambiente virtuale
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Installa dipendenze
pip install -r requirements.txt

# Configura variabili d'ambiente
cp .env.example .env
```

### 4. Configurazione .env

Modifica il file `.env`:

```env
# Token per autenticazione API
API_TOKEN=il_tuo_token_segretissimo

# Configurazione Vertex AI
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
GOOGLE_GENAI_USE_VERTEXAI=True

# Opzionale
DEBUG=false
MAX_IMAGE_SIZE_MB=5
AI_TIMEOUT_SECONDS=30
```

### 5. Avvio

```bash
# Modalità sviluppo
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Modalità produzione
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Endpoints

### Health Check
```bash
GET /health
```

### Virtual Try-On
```bash
POST /api/try-on
Headers:
  X-Token: <your-api-token>  # oppure "Bearer <token>"
  Content-Type: application/json

Body:
{
  "person_image_base64": "base64_encoded_image...",
  "product_image_base64": "base64_encoded_product..."
}
```

Response:
```json
{
  "image_base64": "base64_encoded_result...",
  "processing_time_seconds": 2.34,
  "model": "virtual-try-on-001"
}
```

## Documentazione

- [Vertex AI Virtual Try-On](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/image/generate-virtual-try-on-images)
- [Google GenAI SDK Python](https://googleapis.github.io/python-genai/)
- [Vertex AI Locations](https://cloud.google.com/vertex-ai/generative-ai/docs/learn/locations)
