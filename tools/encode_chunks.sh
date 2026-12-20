#!/bin/bash
# Encode frames in small chunks to avoid OOM, then concat.
set -e
SRC=/tmp/kind_frames
OUT=/home/z/my-project/download/be_kind_for_no_reason_720x1280.mp4
TMP=/tmp/kind_chunks
mkdir -p $TMP
rm -f $TMP/chunk_*.mp4 $TMP/list.txt

CHUNK=96
TOTAL=576
i=0
while [ $i -lt $TOTAL ]; do
  n=$i
  start=$i
  count=$CHUNK
  if [ $((start + count)) -gt $TOTAL ]; then count=$((TOTAL - start)); fi
  ffmpeg -y -v error -framerate 24 -start_number $start \
    -i $SRC/f_%04d.png -frames:v $count \
    -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p \
    $TMP/chunk_$n.mp4 < /dev/null
  echo "file 'chunk_$n.mp4'" >> $TMP/list.txt
  echo "encoded chunk $n ($count frames)"
  i=$((i + CHUNK))
done

ffmpeg -y -v error -f concat -safe 0 -i $TMP/list.txt \
  -c copy -movflags +faststart $OUT < /dev/null
echo "DONE: $OUT"
