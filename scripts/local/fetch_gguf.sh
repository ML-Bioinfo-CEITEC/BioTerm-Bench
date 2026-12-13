#!/usr/bin/env bash
# Download one file from a Hugging Face repo in N parallel byte ranges with curl (resumable,
# retried), join the parts, and verify the SHA-256 against the Hub's LFS metadata.
# usage: fetch_gguf.sh <repo> <file> <out-dir> [N=8]
set -uo pipefail
REPO=$1; FILE=$2; OUT=$3; N=${4:-8}
URL="https://huggingface.co/$REPO/resolve/main/$FILE"
mkdir -p "$OUT/.parts" && cd "$OUT"
META=$(curl -s "https://huggingface.co/api/models/$REPO/paths-info/main" --data-urlencode "paths=$FILE")
SIZE=$(python3 -c "import json,sys;d=json.loads(sys.argv[1])[0];print(d['lfs']['size'])" "$META")
SHA=$(python3 -c "import json,sys;d=json.loads(sys.argv[1])[0];print(d['lfs']['oid'])" "$META")
echo "[$(date +%H:%M:%S)] $FILE size=$SIZE sha256=$SHA parts=$N"
CH=$(( (SIZE + N - 1) / N ))
for i in $(seq 0 $((N-1))); do
  s=$((i*CH)); e=$((s+CH-1)); [ $e -ge $SIZE ] && e=$((SIZE-1)); want=$((e-s+1))
  ( p=".parts/$i"
    for try in $(seq 1 200); do
      have=$( [ -f "$p" ] && stat -f %z "$p" || echo 0 )
      [ "$have" -ge "$want" ] && break
      curl -s -L --max-time 900 -r $((s+have))-$e "$URL" >> "$p" || true
    done ) &
done
wait
cat $(for i in $(seq 0 $((N-1))); do echo ".parts/$i"; done) > "$FILE.tmp"
GOT=$(shasum -a 256 "$FILE.tmp" | cut -d' ' -f1)
if [ "$GOT" = "$SHA" ]; then mv "$FILE.tmp" "$FILE"; rm -r .parts; echo "[$(date +%H:%M:%S)] OK $FILE verified"; else echo "[$(date +%H:%M:%S)] SHA MISMATCH $FILE ($GOT)"; exit 1; fi
