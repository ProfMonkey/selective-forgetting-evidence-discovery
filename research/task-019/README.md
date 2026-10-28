# Task 019 research prototype

## Certificate tests

    cd research/task-019
    python -m unittest -v

The stdlib-only prototype supports positive directed link edges, one target, and transitivity; default limit is 16 records. It imports no production search code.

## Production truth audit (requires complete repository checkout)

From repository root run:

    python research/task-019/run_production_truth_audit.py

This calls actual production generator.generate() for 1,000 synthetic interface-acceptance records, runs production validation, then independently recomputes task supports. It refuses to overwrite existing evidence. The run was attempted in the isolated environment but blocked because only the task 018 package was mounted and DNS prevented cloning. No production dataset was generated here.
