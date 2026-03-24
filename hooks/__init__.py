from hooks.my_hook import my_hook
# from hooks.notify_hook import notify_hook  # 추가 예시

HOOKS = [
    my_hook,
    # notify_hook,
]


def run_all_hooks(context: dict):
    """Hook을 순서대로 실행. 각 Hook의 오류는 격리된다."""
    for hook in HOOKS:
        try:
            hook(context)
        except Exception as e:
            import logging
            logging.getLogger("hooks").error(f"Hook 오류 ({hook.__name__}): {e}")
