from google import genai

from app.core.config import get_settings
from app.llm.gemini import SKIP, pick_model, usable_names


def main():
    key = get_settings().gemini_api_key

    if not key:
        raise SystemExit("Set GEMINI_API_KEY in backend/.env first.")

    client = genai.Client(api_key=key)

    try:
        models = list(client.models.list())

        names = [
            n
            for n in usable_names(models)
            if not any(s in n for s in SKIP)
        ]

        print("Text models available to your key:\n")

        for name in names:
            print(name)

        best = pick_model(names)

        if best:
            print(
                f"\nRecommended: put LLM_MODEL={best} in backend/.env"
            )
        else:
            print("\nNo suitable Gemini text model found.")

    finally:
        client.close()


if __name__ == "__main__":
    main()