#!/usr/bin/env python3
"""
Script di test per Virtual Try-On API

Legge immagini da upload/ (person.jpg e outfit.jpg)
Invia richiesta multipart all'API e salva il risultato in output/result.jpg

Usage:
    python test_api.py
    python test_api.py --url https://tuo-url.run.app
    python test_api.py --token il_tuo_token
"""

import base64
import argparse
import sys
from pathlib import Path
from typing import Optional
import requests
from dotenv import load_dotenv
import os

# Carica variabili d'ambiente da .env
load_dotenv()

# Configurazione default
DEFAULT_API_URL = os.getenv("API_URL", "http://localhost:8000")
DEFAULT_API_TOKEN = os.getenv("API_TOKEN", "il_tuo_token_segretissimo")


def base64_to_image(base64_string: str, output_path: Path) -> None:
    """Salva una stringa base64 come immagine."""
    image_data = base64.b64decode(base64_string)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(image_data)
    print(f"✓ Immagine salvata: {output_path}")


def test_api(
    api_url: str,
    api_token: str,
    person_image_path: Path,
    outfit_image_path: Path,
    output_path: Path,
) -> bool:
    """
    Testa l'API di Virtual Try-On.

    Args:
        api_url: URL base dell'API
        api_token: Token di autenticazione
        person_image_path: Path all'immagine della persona
        outfit_image_path: Path all'immagine dell'outfit
        output_path: Path dove salvare il risultato

    Returns:
        True se il test ha successo, False altrimenti
    """
    print("=" * 60)
    print("🧪 TEST API VIRTUAL TRY-ON")
    print("=" * 60)
    print(f"📡 URL API: {api_url}")
    print(f"👤 Persona: {person_image_path}")
    print(f"👕 Outfit: {outfit_image_path}")
    print(f"💾 Output: {output_path}")
    print()

    # Verifica file esistano
    if not person_image_path.exists():
        print(f"❌ Errore: File non trovato - {person_image_path}")
        print("   Crea la cartella 'upload/' e metti person.jpg")
        return False

    if not outfit_image_path.exists():
        print(f"❌ Errore: File non trovato - {outfit_image_path}")
        print("   Crea la cartella 'upload/' e metti outfit.jpg")
        return False

    # Invia richiesta
    endpoint = f"{api_url.rstrip('/')}/api/try-on"
    headers = {
        "X-Token": api_token,
    }

    print(f"📤 Invio richiesta a: {endpoint}")
    print("   Attendere... (può richiedere 10-30 secondi)")
    print()

    try:
        with open(person_image_path, "rb") as person_file, open(
            outfit_image_path, "rb"
        ) as outfit_file:
            files = {
                "person_image": (person_image_path.name, person_file),
                "product_image": (outfit_image_path.name, outfit_file),
            }
            response = requests.post(
                endpoint,
                files=files,
                headers=headers,
                timeout=60,  # Timeout lungo per elaborazione AI
            )
    except requests.exceptions.ConnectionError:
        print("❌ Errore connessione: Impossibile connettersi al server")
        print(f"   Verifica che l'API sia raggiungibile su: {api_url}")
        return False
    except requests.exceptions.Timeout:
        print("❌ Errore timeout: Il server non ha risposto in tempo")
        print("   L'elaborazione AI potrebbe richiedere più tempo")
        return False
    except Exception as e:
        print(f"❌ Errore richiesta: {e}")
        return False

    # Gestisci risposta
    print(f"📥 Risposta ricevuta: HTTP {response.status_code}")
    print()

    if response.status_code == 200:
        try:
            data = response.json()
            result_base64 = data["image_base64"]
            processing_time = data.get("processing_time_seconds", "N/A")
            model = data.get("model", "N/A")

            print("✅ Successo!")
            print(f"   ⏱️  Tempo elaborazione: {processing_time} secondi")
            print(f"   🤖 Modello: {model}")
            print(f"   📏 Dimensione risposta: {len(result_base64)} caratteri")
            print()

            # Salva immagine risultato
            base64_to_image(result_base64, output_path)
            return True

        except KeyError as e:
            print(f"❌ Errore: Campo mancante nella risposta - {e}")
            print(f"   Risposta: {response.text[:200]}")
            return False
        except Exception as e:
            print(f"❌ Errore elaborazione risposta: {e}")
            return False

    elif response.status_code == 401:
        print("❌ Errore 401: Token non valido")
        print("   Verifica che API_TOKEN sia corretto")
        return False

    elif response.status_code == 400:
        print("❌ Errore 400: Richiesta non valida")
        try:
            error_data = response.json()
            print(f"   Dettaglio: {error_data.get('detail', 'N/A')}")
        except:
            print(f"   Risposta: {response.text[:200]}")
        return False
    elif response.status_code == 413:
        print("❌ Errore 413: File troppo grande")
        try:
            error_data = response.json()
            print(f"   Dettaglio: {error_data.get('detail', 'N/A')}")
        except:
            print(f"   Risposta: {response.text[:200]}")
        return False
    elif response.status_code == 415:
        print("❌ Errore 415: Media type non supportato")
        try:
            error_data = response.json()
            print(f"   Dettaglio: {error_data.get('detail', 'N/A')}")
        except:
            print(f"   Risposta: {response.text[:200]}")
        return False

    else:
        print(f"❌ Errore HTTP {response.status_code}")
        try:
            error_data = response.json()
            print(f"   Dettaglio: {error_data}")
        except:
            print(f"   Risposta: {response.text[:200]}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Test API Virtual Try-On",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Esempi:
  # Test con default (localhost)
  python test_api.py
  
  # Test su Cloud Run
  python test_api.py --url https://tuo-app.run.app
  
  # Test con token custom
  python test_api.py --token mio_token_segretissimo
        """,
    )

    parser.add_argument(
        "--url",
        default=DEFAULT_API_URL,
        help=f"URL base dell'API (default: {DEFAULT_API_URL})",
    )

    parser.add_argument(
        "--token",
        default=DEFAULT_API_TOKEN,
        help="Token di autenticazione",
    )

    parser.add_argument(
        "--person",
        default="upload/person.jpg",
        help="Path immagine persona (default: upload/person.jpg)",
    )

    parser.add_argument(
        "--outfit",
        default="upload/outfit.jpg",
        help="Path immagine outfit (default: upload/outfit.jpg)",
    )

    parser.add_argument(
        "--output",
        default="output/result.jpg",
        help="Path output risultato (default: output/result.jpg)",
    )

    args = parser.parse_args()

    # Converti path
    person_path = Path(args.person)
    outfit_path = Path(args.outfit)
    output_path = Path(args.output)

    # Esegui test
    success = test_api(
        api_url=args.url,
        api_token=args.token,
        person_image_path=person_path,
        outfit_image_path=outfit_path,
        output_path=output_path,
    )

    # Esito
    print()
    print("=" * 60)
    if success:
        print("🎉 TEST COMPLETATO CON SUCCESSO!")
        print(f"📸 Risultato salvato in: {output_path.absolute()}")
    else:
        print("💥 TEST FALLITO")
        print("   Controlla gli errori sopra e riprova")
    print("=" * 60)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
