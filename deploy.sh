#!/bin/bash

# Deploy script per Cloud Run (GRATIS - min instances: 0)
# Esegui: ./deploy.sh
# Legge configurazione da .env (non committare .env su Git!)

set -e

# ============================================
# CONFIGURA QUI
# ============================================
PROJECT_ID="drape-dedf2"  # ← SOSTITUISCI con il tuo Project ID
# ============================================

SERVICE_NAME="drape-vto"
REGION="europe-west1"

# Leggi variabili da .env
if [ -f .env ]; then
    # Carica API_TOKEN da .env
    API_TOKEN=$(grep "^API_TOKEN=" .env | cut -d '=' -f2- | tr -d '"' | tr -d "'")

    if [ -z "$API_TOKEN" ]; then
        echo "❌ ERRORE: API_TOKEN non trovato in .env"
        echo ""
        echo "Aggiungi al file .env:"
        echo "   API_TOKEN=il_tuo_token_segretissimo"
        echo ""
        exit 1
    fi
else
    echo "❌ ERRORE: File .env non trovato"
    echo ""
    echo "Crea il file .env:"
    echo "   cp .env.example .env"
    echo "   nano .env  # Modifica con i tuoi valori"
    echo ""
    exit 1
fi

# Verifica che PROJECT_ID sia stato cambiato
if [ "$PROJECT_ID" = "TUO-PROJECT-ID" ]; then
    echo "❌ ERRORE: Devi configurare PROJECT_ID nello script!"
    echo ""
    echo "Modifica deploy.sh:"
    echo "   PROJECT_ID=\"virtual-try-on-app-123456\"  # ← Il TUO project ID"
    echo ""
    exit 1
fi

# Verifica che gcloud sia installato
if ! command -v gcloud &> /dev/null; then
    echo "❌ ERRORE: gcloud non trovato"
    echo "   Installa: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Verifica autenticazione
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q "@"; then
    echo "❌ ERRORE: Non sei autenticato con gcloud"
    echo "   Esegui: gcloud auth login"
    exit 1
fi

echo "🚀 Deploy Virtual Try-On API su Cloud Run"
echo "=========================================="
echo ""
echo "⚙️  Configurazione:"
echo "   Project ID: $PROJECT_ID"
echo "   Service: $SERVICE_NAME"
echo "   Region: $REGION"
echo "   Min instances: 0 (GRATIS quando idle)"
echo "   Max instances: 5"
echo "   CPU: 0.5 vCPU"
echo "   Memory: 1 GiB"
echo ""
echo "🔐 Token API: ${API_TOKEN:0:10}... (letto da .env)"
echo ""
read -p "Procedere con il deploy? (s/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Ss]$ ]]; then
    echo "❌ Deploy annullato"
    exit 0
fi

echo ""
echo "📦 Step 1/2: Build container..."
gcloud builds submit --tag gcr.io/$PROJECT_ID/$SERVICE_NAME
echo "✅ Build completato"

echo ""
echo "🚀 Step 2/2: Deploy su Cloud Run..."
gcloud run deploy $SERVICE_NAME \
  --image gcr.io/$PROJECT_ID/$SERVICE_NAME \
  --platform managed \
  --region $REGION \
  --allow-unauthenticated \
  --min-instances 0 \
  --max-instances 5 \
  --cpu 0.5 \
  --memory 1Gi \
  --timeout 120s \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=$PROJECT_ID" \
  --set-env-vars "GOOGLE_CLOUD_LOCATION=$REGION" \
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=True" \
  --set-env-vars "API_TOKEN=$API_TOKEN" \
  --set-env-vars "MAX_IMAGE_SIZE_MB=5" \
  --set-env-vars "AI_TIMEOUT_SECONDS=120"

# Ottieni URL
URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')

echo ""
echo "=========================================="
echo "✅ DEPLOY COMPLETATO!"
echo "=========================================="
echo ""
echo "🔗 URL API: $URL"
echo ""
echo "📋 Prossimi passi:"
echo "   1. Test salute:"
echo "      curl $URL/health"
echo ""
echo "   2. Configura Android:"
echo "      Modifica BASE_URL in TryOnActivity.kt:"
echo "      BASE_URL = \"$URL/\""
echo ""
echo "   3. Aggiorna API_TOKEN in Android:"
echo "      apiToken = \"$API_TOKEN\""
echo ""
echo "📊 Costi (basati su tempo elaborazione reale ~45s):"
echo "   • ~10.000 richieste/mese GRATIS"
echo "   • Oltre: ~$0.00040/richiesta (CPU+RAM)"
echo "   • Timeout: 120s ( sufficiente per elaborazione AI )"
echo ""
echo "📝 Per aggiornare:"
echo "   Modifica codice → ./deploy.sh"
echo ""
