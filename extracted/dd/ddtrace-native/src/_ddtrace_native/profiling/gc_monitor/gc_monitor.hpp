#pragma once

#include <array>
#include <atomic>
#include <condition_variable>
#include <cstdint>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace Datadog {

struct GCGenStats
{
    uint64_t n{ 0 };     // collection count
    uint64_t col{ 0 };   // objects collected
    uint64_t uncol{ 0 }; // uncollectable objects
};

// One first-order edge in the type reference graph: "this holder type retains
// `ic` instances of `held_idx`, together retaining `ts` shallow bytes". The
// producer emits the flat graph (see GCMonitor::serialize) and the consumer
// reconstructs any tree it wants from it -- no tree is materialized natively.
struct GCRefEdge
{
    uint32_t held_idx{ 0 }; // index into the type table of the held type
    uint64_t ic{ 0 };       // number of held instances reached from the holder type
    uint64_t ts{ 0 };       // shallow bytes those held instances retain
};

class GCMonitor
{
  public:
    static GCMonitor& get();

    // Start the background thread with the given configuration.
    // Calling start() when already running is a no-op and does not change configuration.
    void start(uint64_t interval_ms, bool referrers_enabled);

    // Signal the background thread to stop and return immediately.
    // No final snapshot is taken, and the last one is removed from the uploads. Safe to call from any thread.
    void stop();

    // pthread_atfork handlers. Installed on the first successful start().
    // prefork:         held on the parent so fork() sees a consistent state.
    // postfork_parent: releases what prefork acquired, parent thread lives on.
    // postfork_child:  the parent's std::thread does not exist in the child.
    //                  Reset the sync primitives via placement-new (they may
    //                  be inherited in an undefined state), clear the state,
    //                  and re-arm a fresh sampling thread if we were running.
    void prefork();
    void postfork_parent();
    void postfork_child();

  private:
    GCMonitor() = default;
    GCMonitor(const GCMonitor&) = delete;
    GCMonitor& operator=(const GCMonitor&) = delete;

    void thread_main(uint64_t generation);
    void take_snapshot(uint64_t generation);
    void install_atfork_once();

    // Serialize the reference graph + gc stats and attach the JSON to the next profile upload,
    // unless `generation` is no longer current. This does not need to be called with the GIL held.
    // `adjacency` is parallel to `type_table` (adjacency[holder] = its first-order edges);
    // `type_sizes` is the per-type total shallow bytes; `roots` is the ordered
    // set of types to expose as reconstruction roots. These three are empty when referrers are off.
    // `truncated` tells that collection hit a limit, so `adjacency` is incomplete.
    void serialize(const std::array<GCGenStats, 3>& gen_stats,
                   const std::array<GCGenStats, 3>& delta_stats,
                   bool gc_enabled,
                   const std::array<int, 3>& thresholds,
                   int garbage_count,
                   const std::vector<std::string>& type_table,
                   const std::vector<uint32_t>& type_counts,
                   const std::vector<uint64_t>& type_sizes,
                   const std::vector<std::vector<GCRefEdge>>& adjacency,
                   const std::vector<uint32_t>& roots,
                   bool truncated,
                   uint64_t generation);

    std::thread _thread;
    mutable std::mutex _mutex;
    std::condition_variable _cv;
    bool _started{ false };
    // Bumped by every start() and stop(). A worker exits once it differs from the generation it was
    // started with, so a worker that has not yet seen a stop() cannot keep running after a restart.
    // Written with _mutex held; serialize() reads it without _mutex.
    std::atomic<uint64_t> _generation{ 0 };
    // Makes the generation check and the publish in serialize() atomic with respect to the removal
    // in stop(). Never taken in prefork(), and never held while _mutex is taken.
    std::mutex _publish_mutex;

    uint64_t _interval_ms{ 60000 };
    bool _referrers_enabled{ false };

    // Cross-snapshot state (only accessed by a worker with the GIL held)
    std::array<GCGenStats, 3> _prev_gen_stats{};

    // Snapshot of _started captured in prefork() so postfork_child() can
    // decide whether to re-arm the sampling thread; postfork_child() clears
    // _started itself as part of resetting per-process state.
    bool _was_running_at_fork{ false };
};

} // namespace Datadog
