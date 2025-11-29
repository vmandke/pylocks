import copy
from enum import Enum
from typing import List, Dict, Type
from functools import partial


class LockOneProcessState(Enum):
    INITIAL = 0
    RUNNING = 1
    SUSPENDED = 2
    WAITING = 3

class SystemState(Enum):
    INCORRECT = 0
    DEADLOCK = 1
    INVALID = 2
    GOOD = 3

global_state = {

}
system_discovery = {
    SystemState.DEADLOCK: [],
    SystemState.INCORRECT: [],
    SystemState.INVALID: [],
    SystemState.GOOD: [],
}
all_possible_paths = []


def get_all_possible_paths(all_process_instructions: Dict[str, List], current_path):
    if all(len(all_process_instructions[proc]) == 0 for proc in all_process_instructions):
        all_possible_paths.append(current_path)
    else:
        for proc in all_process_instructions:
            if len(all_process_instructions[proc]) == 0:
                continue
            copy_all_process_instructions: Dict[str, List] = copy.deepcopy(all_process_instructions)
            new_path = copy.deepcopy(current_path)
            proc_instructions = copy_all_process_instructions[proc]
            new_path.append(proc_instructions[0])
            copy_all_process_instructions[proc] = copy_all_process_instructions[proc][1:]
            get_all_possible_paths(copy_all_process_instructions, new_path)


def write(process_id, multiple_states):
    for variable_name, value in multiple_states.items():
        global_state[variable_name] = value

def read(process_id, variable_name):
    value = global_state[variable_name]
    return value

def wait(process_id, expected_states):
    global_state[f"{process_id}_wait_count"] -= 1
    # All waits are exhausted
    if global_state[f"{process_id}_wait_count"] == 0:
        stuck = all(global_state[k] != v for k, v in expected_states.items())
        if stuck:
            global_state[f"{process_id}_state"] = LockOneProcessState.WAITING
        else:
            global_state[f"{process_id}_state"] = LockOneProcessState.RUNNING
            # This is the critical section
            ...


def lock_peterson_unlock(process_id, variable_name, future_value):
    if global_state[f"{process_id}_state"] == LockOneProcessState.WAITING:
        # These are actually invalid paths, generated due to the very simplistic simulation
        raise RuntimeError(f"Waiting Process cannot be unlocked")
    global_state[f"{process_id}_state"] = LockOneProcessState.INITIAL
    global_state["victim"] = process_id
    global_state[variable_name] = future_value

def get_lock_peterson_instructions(process_id, other_process_id):
    expected_states = {
        "victim": other_process_id,
        f"flag_{other_process_id}": False
    }
    multiple_write_states = {
        f"flag_{process_id}": True,
        "victim": process_id,
    }
    return [
        partial(write, process_id, multiple_write_states),
        partial(wait, process_id,expected_states),
        # We add another wait so that we get a `GOOD` path; Other process needs to unblock
        partial(wait, process_id, expected_states),
        partial(lock_peterson_unlock, process_id, f"flag_{process_id}", False)
    ]

def reset_global_state():
    global global_state
    global_state = {
        "victim": None,
        "a_state": LockOneProcessState.INITIAL,
        "b_state": LockOneProcessState.INITIAL,
        "flag_b": False,
        "flag_a": False,
        "a_wait_count": 2,
        "b_wait_count": 2,
    }

def setup():
    reset_global_state()
    all_process_instructions = {
        "a": get_lock_peterson_instructions("a", "b"),
        "b": get_lock_peterson_instructions("b", "a")
    }
    get_all_possible_paths(all_process_instructions, [])

def explore_path(instructions, process_ids) -> SystemState:
    reset_global_state()
    for inst in instructions:
        if all(global_state[f"{process_id}_state"] == LockOneProcessState.RUNNING for process_id in process_ids):
            return SystemState.INCORRECT
        if all(global_state[f"{process_id}_state"] == LockOneProcessState.WAITING for process_id in process_ids):
            return SystemState.DEADLOCK
        # Run instruction
        try:
            inst()
        except RuntimeError:
            # These are actually invalid paths, generated due to the very simplistic simulation
            # eg: Calling Unlock if the process is still waiting...
            return SystemState.INVALID
    return SystemState.GOOD

def print_path(instructions):
    for inst in instructions:
        args = inst.args
        func_name = inst.func.__name__
        print(f"Process ID: {args[0]} :: {func_name} : {args[1:]}")


if __name__ == "__main__":
    setup()
    print(f"Found {len(all_possible_paths)} paths")
    for path in all_possible_paths:
        retval = explore_path(path, ["a", "b"])
        system_discovery[retval].append(path)
    print(system_discovery)
    assert len(system_discovery[SystemState.INCORRECT]) == 0
    assert len(system_discovery[SystemState.DEADLOCK]) == 0
    print("Good example ----")
    print_path(system_discovery[SystemState.GOOD][0])
