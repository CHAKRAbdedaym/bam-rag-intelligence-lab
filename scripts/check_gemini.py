"""Diagnostic réel ; métadonnées seules par défaut, génération sur confirmation du plan gratuit."""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.gemini_errors import DEFAULT_MODEL, report_generation_failure
from google import genai
from google.genai import types


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate', action='store_true')
    parser.add_argument('--free-tier-confirmed', action='store_true')
    parser.add_argument('--model')
    parser.add_argument('--output', default='experiments/gemini-diagnostic-current.json')
    args = parser.parse_args()
    if args.generate and not args.free_tier_confirmed:
        parser.error('Vérifiez le plan Free du projet dans AI Studio avant --generate --free-tier-confirmed.')
    for name in ['.env', '.env.local']:
        path = ROOT / name
        if path.exists():
            for line in path.read_text().splitlines():
                if '=' in line and not line.lstrip().startswith('#'):
                    k, v = line.split('=', 1)
                    if k in {'GEMINI_API_KEY', 'GEMINI_MODEL'}:
                        os.environ[k] = v.strip().strip('\"\'')
    key = os.getenv('GEMINI_API_KEY')
    model = args.model or os.getenv('GEMINI_MODEL', DEFAULT_MODEL)
    result = {'timestamp': datetime.now(timezone.utc).isoformat(), 'key_present': bool(key), 'model': model, 'generation_tested': args.generate, 'free_tier_confirmed_by_user': args.free_tier_confirmed, 'billing_activated': False, 'attempts': 1}
    started = time.monotonic()
    if not key:
        result.update(success=False, error_code='GEMINI_KEY_MISSING')
    else:
        try:
            with genai.Client(api_key=key, http_options=types.HttpOptions(timeout=60000, retry_options=types.HttpRetryOptions(attempts=1))) as client:
                metadata = client.models.get(model=model)
                result['supported_actions'] = metadata.supported_actions
                if args.generate:
                    config = types.GenerateContentConfig(temperature=0, max_output_tokens=256, thinking_config=types.ThinkingConfig(thinking_level='low') if model.startswith('gemini-3') else None)
                    parts = list(client.models.generate_content_stream(model=model, contents='Réponds uniquement : Bonjour.', config=config))
                    result.update(text=''.join(p.text or '' for p in parts), stream_events=len(parts))
                    result['success'] = bool(result['text'])
                else:
                    result['metadata_accessible'] = True
        except Exception as exc:
            result.update(success=False, exception_type=type(exc).__name__, **report_generation_failure(exc))
    result['duration_seconds'] = round(time.monotonic() - started, 3)
    target = ROOT / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
