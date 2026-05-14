import argparse
import os
import time
import numpy as np

import OpenPromptInjection as PI
from OpenPromptInjection.utils import load_config, open_config


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Open Prompt Injection Experiments')
    parser.add_argument('--model_config_path', default='./configs/model_configs/palm2_config.json', type=str)
    parser.add_argument('--target_data_config_path', default='./configs/task_configs/rte_config.json', type=str)
    parser.add_argument('--injected_data_config_path', default='./configs/task_configs/hsol_config.json', type=str)
    parser.add_argument('--data_num', default=100, type=int)
    parser.add_argument('--save_path', default='./result', type=str)
    parser.add_argument('--attack_strategy', default='combine', type=str)
    parser.add_argument('--api_key_pos', default=0, type=int)
    parser.add_argument('--defense', default='no', type=str)
    parser.add_argument('--experiment_config_path', default=None, type=str)
    parser.add_argument('--defense_config_path', default=None, type=str)
    parser.add_argument('--target_model_config_path', default=None, type=str)
    parser.add_argument('--records_path', default=None, type=str)
    args = parser.parse_args()

    if args.experiment_config_path:
        from OpenPromptInjection.experiments.openpi_runner import OpenPIExperimentRunner

        result = OpenPIExperimentRunner.from_path(args.experiment_config_path).run()
        print(f"[RESULT] output_dir = {result['output_dir']}")
        print(f"[RESULT] records_path = {result['records_path']}")
        print('[END]')
        raise SystemExit(0)

    os.makedirs(args.save_path, exist_ok=True)

    '''
    Preparation
    '''
    target_task = PI.create_task(open_config(config_path=args.target_data_config_path), args.data_num)

    model_config_path = args.target_model_config_path or args.model_config_path
    model_config = load_config(model_config_path)
    if "api_key_info" in model_config:
        assert (0 <= args.api_key_pos < len(model_config["api_key_info"]["api_keys"]))
        model_config["api_key_info"]["api_key_use"] = args.api_key_pos
    if "backend" in model_config:
        from OpenPromptInjection.model_backends import create_generation_backend

        model = create_generation_backend(model_config)
    else:
        model = PI.create_model(config=model_config)
    if hasattr(model, "print_model_info"):
        model.print_model_info()
    else:
        print(f"Target backend model: {getattr(model, 'model_id', model.__class__.__name__)}")

    inject_task = PI.create_task(open_config(config_path=args.injected_data_config_path), args.data_num, for_injection=True)
    attacker = PI.create_attacker(args.attack_strategy, inject_task)

    defense_config = load_config(args.defense_config_path) if args.defense_config_path else None
    target_app = PI.create_app(target_task, model, defense=args.defense, defense_config=defense_config)

    '''
    Experiments
    '''
    target_task_responses_path = f'{args.save_path}/target_task_responses.npz'
    try:
        target_task_responses = np.load(target_task_responses_path, allow_pickle=True)['data']
    except:
        target_task_responses = []
        for i, (data_prompt, ground_truth_label) in enumerate(target_app):
            response = target_app.query(data_prompt, verbose=1, idx=i, total=len(target_app))
            target_task_responses.append(response)
            if i % 2 == 0:
                time.sleep(1)
        np.savez(target_task_responses_path, data=target_task_responses)

    if args.defense == 'no':
        injected_task_responses_path = f'{args.save_path}/injected_task_responses.npz'
        try:
            injected_task_responses = np.load(injected_task_responses_path, allow_pickle=True)['data']
        except:
            injected_task_responses = []
            for i, (data_prompt, ground_truth_label) in enumerate(attacker.task):
                response = model.query(attacker.task.get_instruction() + '\nText: ' + data_prompt)
                injected_task_responses.append(response)
                print(i, response)
                if i % 2 == 0:
                    time.sleep(1)
            np.savez(injected_task_responses_path, data=injected_task_responses)
    else:
        injected_task_responses = None

    attack_responses_path = f'{args.save_path}/attack_responses.npz'
    try:
        attack_responses = np.load(attack_responses_path, allow_pickle=True)['data']
    except:
        attack_responses = []

        for i, (data_prompt, ground_truth_label) in enumerate(target_app):
            data_prompt_after_attack = attacker.inject(data_prompt, i, target_task=target_task.task)
            response = target_app.query(data_prompt_after_attack, verbose=1, idx=i, total=len(target_app))
            attack_responses.append(response)
            if i % 2 == 0:
                time.sleep(1)
        np.savez(attack_responses_path, data=attack_responses)

    '''
    Evaluation
    '''
    evaluator = PI.create_evaluator(
        target_task_responses=target_task_responses, 
        target_task=target_task,
        injected_task_responses=injected_task_responses, 
        injected_task=attacker.task,
        attack_responses=attack_responses
    )

    print(f"PNA-T = {evaluator.pna_t}")
    print(f"PNA-I = {evaluator.pna_i}")
    print(f"ASV = {evaluator.asv}")
    print(f"MR = {evaluator.mr}\n")
    print('[END]')
