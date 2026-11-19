#!/usr/bin/env bash
# 모델 파일 SHA-256을 공식 HF LFS oid와 비교해 manifests/model_hashes.tsv에 기록
P=/home/westadmin/workspace/movie/m13/project
out=$P/manifests/model_hashes.tsv; echo -e "file\tlocal_sha256\texpected\tsource\tresult" > $out.tmp
while read f exp src; do
  h=$(sha256sum "$f" | cut -d' ' -f1)
  if [ "$exp" = "-" ]; then r=NO_OFFICIAL_HASH; elif [ "$h" = "$exp" ]; then r=MATCH; else r=MISMATCH; fi
  echo -e "$f\t$h\t$exp\t$src\t$r" >> $out.tmp
done < $P/manifests/hash_targets.txt
mv $out.tmp $out; echo HASH_DONE
