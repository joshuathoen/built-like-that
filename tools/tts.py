"""ElevenLabs TTS with character timestamps -> mp3 + alignment json.
usage: python3 tools/tts.py VOICE_ID MODEL_ID "text" out_basename"""
import sys, json, base64, os, urllib.request
voice, model, text, out = sys.argv[1:5]
stability = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
key = os.environ["ELEVENLABS_API_KEY"]
body = {"text": text, "model_id": model}
if model == "eleven_v3":
    body["voice_settings"] = {"stability": stability}
else:
    body["voice_settings"] = {"stability": 0.45, "similarity_boost": 0.8, "style": 0.15, "use_speaker_boost": True}
req = urllib.request.Request(
    f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128",
    data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
try:
    r = json.load(urllib.request.urlopen(req))
except urllib.error.HTTPError as e:
    sys.exit(f"HTTP {e.code}: {e.read().decode()[:300]}")
open(out + ".mp3", "wb").write(base64.b64decode(r["audio_base64"]))
json.dump(r.get("normalized_alignment") or r["alignment"], open(out + ".alignment.json", "w"))
print("ok", out)
