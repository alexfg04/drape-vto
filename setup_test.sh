#!/bin/bash

# Setup cartelle per test API

echo "📁 Setup cartelle di test..."

# Crea cartelle
mkdir -p upload
mkdir -p output

echo "✅ Cartelle create:"
echo "   📂 upload/  - Metti qui person.jpg e outfit.jpg"
echo "   📂 output/  - Qui verrà salvato result.jpg"
echo ""
echo "📝 Istruzioni:"
echo "   1. Metti person.jpg in upload/"
echo "   2. Metti outfit.jpg in upload/ (immagine con top+bottom+shoes)"
echo "   3. Esegui: python test_api.py"
echo "   4. Il risultato sarà in output/result.jpg"
echo ""
