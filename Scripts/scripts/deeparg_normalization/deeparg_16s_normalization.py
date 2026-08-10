import os
import sys

import deeparg.short_reads_pipeline.quantification.quantificationClass as quant
import deeparg.short_reads_pipeline.quantification.normalizationClass as norm
import deeparg.short_reads_pipeline.pipeline.d16spipelineClass as d16s_module

DB_DIR = os.path.expanduser("~/shared/deeparg_db")
GG13_PREFIX = os.path.join(DB_DIR, "gg13", "dataset")

# Confirmed via `deeparg short_reads_pipeline --help`: --gene_coverage
# defaults to 1 (meaning 1%). The wrapper divides this by 100 before
# passing it to normalize() as covi, so the real effective threshold is
# 0.01 -- a lenient filter that keeps hits covering as little as 1% of
# the reference gene. Keeping DeepARG's own default, per your call.
COVERAGE_PERCENT = 1.0

d16sPipe = d16s_module.d16sPipe()


def ensure_symlink(real_path, link_path):
    """Create link_path -> real_path if it doesn't already exist."""
    if not os.path.exists(link_path):
        os.symlink(real_path, link_path)


def resolve_origin_dir(origin_dir):
    """
    Your actual folder layout names every populated origin folder with
    a "_trimmed" suffix (cattle_trimmed, bison_trimmed, etc.) -- this
    lets you pass either "cattle" or "cattle_trimmed" and get the same
    result, instead of needing to remember the exact suffixed name.
    """
    if not origin_dir.endswith("_trimmed"):
        origin_dir = origin_dir + "_trimmed"
    return origin_dir


def main(origin_dir, start, end):
    origin_dir = resolve_origin_dir(origin_dir)

    fasta_dir = os.path.expanduser(
        "~/shared/deeparg_full/fasta/{}".format(origin_dir))
    out_dir = os.path.expanduser(
        "~/shared/deeparg_full/output/{}".format(origin_dir))

    if not os.path.isdir(fasta_dir):
        print("ERROR: fasta directory not found: {}".format(fasta_dir))
        sys.exit(1)
    if not os.path.isdir(out_dir):
        print("ERROR: output directory not found: {}".format(out_dir))
        sys.exit(1)
    norm_dir = os.path.join(out_dir, "normalized")

    if not os.path.exists(norm_dir):
        os.makedirs(norm_dir)

    fasta_files = sorted(
        f for f in os.listdir(fasta_dir) if f.endswith("_trimmed.fasta")
    )
    print("Total fasta files found: {}".format(len(fasta_files)))
    print("Normalized outputs will be written to: {}".format(norm_dir))

    batch = fasta_files[start - 1:end]

    for fasta_name in batch:
        sample = fasta_name[:-len("_trimmed.fasta")]

        real_fasta_path = os.path.join(fasta_dir, fasta_name)
        real_arg_path = os.path.join(out_dir, "{}.mapping.ARG".format(sample))

        if not os.path.exists(real_arg_path):
            print("Skipping {}: no .mapping.ARG file found".format(sample))
            continue

        # Symlinks live inside norm_dir -- every downstream output file
        # gets written next to them, i.e. inside norm_dir, since
        # DeepARG's functions just suffix whatever path they're given.
        link_fasta_path = os.path.join(norm_dir, fasta_name)
        link_arg_path = os.path.join(norm_dir, "{}.mapping.ARG".format(sample))
        ensure_symlink(real_fasta_path, link_fasta_path)
        ensure_symlink(real_arg_path, link_arg_path)

        subtype_out = link_arg_path + ".merged.quant.subtype"
        if os.path.exists(subtype_out):
            print("Skipping {}: normalized output already exists".format(sample))
            continue

        print("=== Processing {} ===".format(sample))

        print("Step 1: gene-length correction on {}".format(link_arg_path))
        if not quant.merge(link_arg_path, DB_DIR):
            print("FAILED gene-length correction for {}".format(sample))
            continue

        print("Step 2: 16S read counting on {}".format(link_fasta_path))
        if not d16sPipe.run(link_fasta_path, ggdata=GG13_PREFIX):
            print("FAILED 16S counting for {}".format(sample))
            continue

        print("Step 3: final normalization for {}".format(sample))
        norm.normalize(
            link_fasta_path + ".sorted.bam.merged.quant",
            link_arg_path + ".merged.quant",
            COVERAGE_PERCENT / 100.0,
            {}
        )

        print("Finished {}\n".format(sample))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python deeparg_16s_normalization.py <origin_dir> <start> <end>")
        sys.exit(1)
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))