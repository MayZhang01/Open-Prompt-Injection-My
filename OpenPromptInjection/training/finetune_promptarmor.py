import argparse


def main(argv=None):
    parser = argparse.ArgumentParser(description="PromptArmor LoRA SFT entry point.")
    parser.add_argument("--train_jsonl", required=True)
    parser.add_argument("--model_name_or_path", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--adapter_path", default=None)
    args = parser.parse_args(argv)
    raise NotImplementedError(
        "PromptArmor SFT data generation is implemented in build_defense_trainset.py. "
        "Full LoRA training should be wired here with TRL/Transformers for this "
        f"environment. Requested output_dir={args.output_dir}."
    )


if __name__ == "__main__":
    main()
