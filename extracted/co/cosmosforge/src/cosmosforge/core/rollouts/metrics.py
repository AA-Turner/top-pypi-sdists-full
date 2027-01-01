"""Metrics shared by final and in-progress Harbor rollout reports."""


def metrics(rewards, valid):
    if not valid:
        return dict(best_at_n=None, mean_at_n=None, pass_at_n=None)
    best = max(rewards)
    return dict(best_at_n=best, mean_at_n=sum(rewards) / len(rewards),
                pass_at_n=int(any(reward >= 1.0 for reward in rewards)))
