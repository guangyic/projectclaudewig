#!/usr/bin/env bash
# Download the open datasets and piano samples into data/ (git-ignored; about 1 GB).
# DCML corpora and ASAP: CC BY-NC-SA 4.0. Salamander Grand Piano: CC BY 3.0, Alexander Holm.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/raw data/piano
corpora="beethoven_piano_sonatas mozart_piano_sonatas chopin_mazurkas schumann_kinderszenen grieg_lyric_pieces
tchaikovsky_seasons dvorak_silhouettes liszt_pelerinage medtner_tales cpe_bach_keyboard jc_bach_sonatas wf_bach_sonatas
kozeluh_sonatas scarlatti_sonatas handel_keyboard bach_en_fr_suites couperin_clavecin pleyel_quartets mendelssohn_quartets ABC"
for r in $corpora; do
  [ -d "data/raw/$r" ] && continue
  git clone -q --depth 1 --filter=blob:none --sparse "https://github.com/DCMLab/$r.git" "data/raw/$r"
  git -C "data/raw/$r" sparse-checkout set notes measures harmonies
  echo "fetched $r"
done
[ -d data/raw/asap-dataset ] || git clone -q --depth 1 https://github.com/fosfrancesco/asap-dataset.git data/raw/asap-dataset
if [ -z "$(find data/piano -name '*.wav' -print -quit)" ]; then
  curl -fL --retry 5 -C - -o data/piano/sal.tar.xz \
    "https://freepats.zenvoid.org/Piano/SalamanderGrandPiano/SalamanderGrandPianoV3+20161209_44khz16bit.tar.xz"
  tar -xf data/piano/sal.tar.xz -C data/piano
fi
echo done
