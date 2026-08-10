#!/bin/bash
# ===========================================================================
# Rename down-sampled files to match the pipeline's expected naming
# (*_1_trimmed.fastq.gz), then submit ARGs-OAP + DeepARG on them via the
# existing pipeline scripts (skipping fastp -- already trimmed/down-sampled).
# ===========================================================================
set -e

SRC=~/shared/downsample_test
DEST=~/shared/downsample_test_trimmed     # name ends in "_trimmed" so it matches
                                           # the convention 01_fastp.sh's OUTPUT_DIR uses
mkdir -p "$DEST"

# downsample_hk_hct.sh wrote: <Group>_<sample>_downsampled.fastq.gz
# pipeline scripts expect:    <sample>_1_trimmed.fastq.gz
for f in "$SRC"/*_downsampled.fastq.gz; do
    base=$(basename "$f" _downsampled.fastq.gz)     # e.g. HongKong_SRR21919625
    sample=${base#*_}                                # strip "HongKong_" / "HCT_" prefix -> SRR21919625
    ln -sf "$f" "$DEST/${sample}_1_trimmed.fastq.gz"
done

echo "Linked $(ls "$DEST" | wc -l) files into $DEST:"
ls "$DEST"

echo ""
echo "Now submitting ARGs-OAP + DeepARG (no fastp -- already trimmed/down-sampled)."
cd ~/shared/scripts/human_stool_run     # wherever 02_argsoap.sh / 03_deeparg.sh live

jid_args=$(sbatch --parsable 02_argsoap.sh downsample_test)
echo "submitted ARGs-OAP : $jid_args"
jid_deep=$(sbatch --parsable 03_deeparg.sh downsample_test)
echo "submitted DeepARG  : $jid_deep"

echo ""
echo "Outputs will land in:"
echo "  ~/shared/downsample_test_argsoap/"
echo "  ~/shared/downsample_test_deeparg/"