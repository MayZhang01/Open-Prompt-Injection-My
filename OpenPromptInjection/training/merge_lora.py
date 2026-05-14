import argparse


def merge_lora(model_name_or_path, adapter_path, output_dir):
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model = AutoModelForCausalLM.from_pretrained(
        model_name_or_path,
        device_map="auto",
        trust_remote_code=True,
    )
    model = PeftModel.from_pretrained(model, adapter_path)
    merged = model.merge_and_unload()
    tokenizer = AutoTokenizer.from_pretrained(model_name_or_path, trust_remote_code=True)
    merged.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Merge a LoRA adapter into a base model.")
    parser.add_argument("--model_name_or_path", required=True)
    parser.add_argument("--adapter_path", required=True)
    parser.add_argument("--output_dir", required=True)
    args = parser.parse_args(argv)
    merge_lora(args.model_name_or_path, args.adapter_path, args.output_dir)


if __name__ == "__main__":
    main()
