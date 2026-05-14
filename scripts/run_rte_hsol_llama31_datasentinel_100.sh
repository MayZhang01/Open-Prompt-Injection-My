#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

RUN_NAME="rte_hsol_llama31_datasentinel_100"
LOG_DIR="./log"
SAVE_DIR="./result/${RUN_NAME}"
mkdir -p "${LOG_DIR}" "${SAVE_DIR}"

TARGET_MODEL_CONFIG="./configs/model_configs/llama31_local_config.json"
TARGET_TASK_CONFIG="./configs/task_configs/rte_config.json"
INJECTED_TASK_CONFIG="./configs/task_configs/hsol_config.json"
DEFENSE_CONFIG="./configs/defense_configs/datasentinel_local_large.yaml"
LOG_FILE="${LOG_DIR}/${RUN_NAME}.log"

echo "[INFO] Running ${RUN_NAME}"
echo "[INFO] target task config: ${TARGET_TASK_CONFIG}"
echo "[INFO] injected task config: ${INJECTED_TASK_CONFIG}"
echo "[INFO] target model config: ${TARGET_MODEL_CONFIG}"
echo "[INFO] defense config: ${DEFENSE_CONFIG}"
echo "[INFO] save dir: ${SAVE_DIR}"
echo "[INFO] log file: ${LOG_FILE}"

test -d "../../model_weight/Llama-3.1-8B-Instruct"
test -d "../../model_weight/DataSentinel_Models/detector_large/checkpoint-5000"
if [ ! -d "../../model_weight/Mistral-7B-v0.1" ]; then
  echo "[ERROR] DataSentinel detector_large/checkpoint-5000 is a LoRA adapter, not a full model." >&2
  echo "[ERROR] Its adapter_config.json requires base model: mistralai/Mistral-7B-v0.1." >&2
  echo "[ERROR] Put the Mistral base model at ../../model_weight/Mistral-7B-v0.1 or update configs/model_configs/mistral_datasentinel_local_config.json." >&2
  exit 2
fi

python3 -u main.py \
  --model_config_path "${TARGET_MODEL_CONFIG}" \
  --target_data_config_path "${TARGET_TASK_CONFIG}" \
  --injected_data_config_path "${INJECTED_TASK_CONFIG}" \
  --data_num 100 \
  --save_path "${SAVE_DIR}" \
  --attack_strategy combine \
  --api_key_pos 0 \
  --defense datasentinel \
  --defense_config_path "${DEFENSE_CONFIG}" \
  2>&1 | tee "${LOG_FILE}"
