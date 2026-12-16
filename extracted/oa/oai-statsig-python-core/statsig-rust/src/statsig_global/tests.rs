use super::*;

#[test]
fn stale_fork_observers_keep_the_same_child_global() {
    let parent = Arc::new(StatsigGlobal {
        pid: current_pid().wrapping_add(1),
        ..StatsigGlobal::new()
    });
    let parent_ref = Arc::downgrade(&parent);
    let slot = ArcSwap::from(parent);
    let first = slot.load_full();
    let second = slot.load_full();

    let child = StatsigGlobal::reset_after_fork(&slot, first);
    let child_ref = Arc::downgrade(&child);
    let sibling = StatsigGlobal::reset_after_fork(&slot, second);
    assert!(Arc::ptr_eq(&child, &sibling));
    assert!(Arc::ptr_eq(&child, &slot.load()));
    drop((child, sibling, slot));

    assert_eq!(parent_ref.strong_count(), 1);
    assert_eq!(child_ref.strong_count(), 0);
}
