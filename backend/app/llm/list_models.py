"""List the Gemini models your API key can use:  python -m app.llm.list_models"""
from google import genai

from app.core.config import get_settings
from app.llm.gemini import SKIP, pick_model, usable_names


def main() -> None:
    key = get_settings().gemini_api_key
    if not key:
        raise SystemExit("Set GEMINI_API_KEY in backend/.env first.")
    names = [n for n in usable_names(list(genai.Client(api_key=key).models.list())) if not any(s in n for s in SKIP)]
    print("Text models available to your key:")
    for n in names:
        print("  ", n)
    best = pick_model(names)
    if best:
        print(f"\nRecommended: put  LLM_MODEL={best}  in backend/.env, then restart the backend.")
        print("(If LLM_MODEL is left blank the app now picks a working model automatically.)")


if __name__ == "__main__":
    main()
