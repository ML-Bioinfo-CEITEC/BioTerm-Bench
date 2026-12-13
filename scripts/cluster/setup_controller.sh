#!/usr/bin/env bash
# Run INSIDE the controller pod once. Installs uv, harbor 0.25.0, kubectl, and
# builds /work/tasks52 (frozen v1.0 50 + David's 2 extra tasks).
set -euo pipefail
mkdir -p /work/home/bin && cd /work
git config --global --add safe.directory '*'
[ -d BioTerm-Bench ] || git clone https://github.com/ML-Bioinfo-CEITEC/BioTerm-Bench.git
cd BioTerm-Bench && git fetch -q origin
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install --force 'harbor==0.25.0' --with kubernetes --with huggingface_hub
KV=$(curl -Ls https://dl.k8s.io/release/stable.txt)
[ -x /work/home/bin/kubectl ] || { curl -Lso /work/home/bin/kubectl "https://dl.k8s.io/release/$KV/bin/linux/amd64/kubectl"; chmod +x /work/home/bin/kubectl; }
rm -rf /work/tasks52 && mkdir -p /work/tasks52
awk -F'\t' 'NR>1{print $2}' configs/benchmark_v1.0_tasks.tsv | while read t; do cp -r "tasks/$t" /work/tasks52/; done
for t in assembly-vs-reference-sv kmer-genome-profile; do
  mkdir -p /work/tasks52/$t && git archive origin/dvdkouril/new-tasks "tasks/$t" | tar -x -C /tmp && cp -r /tmp/tasks/$t/. /work/tasks52/$t/
done
echo "tasks: $(ls /work/tasks52 | wc -l)"; harbor --version; kubectl version --client | head -1
