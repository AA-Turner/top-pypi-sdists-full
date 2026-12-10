/*
 * Delete all Store items, threads, and runs from the last benchmark run for consistent tests
 * The default benchmark server has a thread TTL of one hour that should clean things up too so this doesn't run too long.
 */

// Defaults from environment (used when run directly)
const DEFAULT_BASE_URL = process.env.BASE_URL || 'http://localhost:9123';
const DEFAULT_LANGSMITH_API_KEY = process.env.LANGSMITH_API_KEY;

// There is no bulk delete endpoint (only DELETE /threads/{id}), so deletion
// fans out client side. Serial deletion took 55 and 80 minutes for two cleanups
// in one capacity run. Kept modest because this load lands on the deployment we
// are about to measure.
// Guarded: a 0 would produce zero workers, which the stall check below would
// then report as "cleanup stalled" and send someone hunting a server problem.
const CONCURRENCY = Math.max(1, Number(process.env.CLEAN_CONCURRENCY) || 20);

/**
 * Run `worker` over `items` with at most CONCURRENCY in flight.
 * Returns the number that succeeded.
 */
async function forEachConcurrent(items, worker) {
    let index = 0;
    let succeeded = 0;
    const runners = Array.from({ length: Math.min(CONCURRENCY, items.length) }, async () => {
        while (index < items.length) {
            const item = items[index++];
            if (await worker(item)) succeeded++;
        }
    });
    await Promise.all(runners);
    return succeeded;
}

// Each cleanup phase starts with a search and fails the cleanup if the search
// fails, which costs the capacity cell that follows. A single request can fail
// transiently: the API-key check behind it calls the control plane, and when
// all of the server's own attempts at that call fail, the request is a 500.
const MAX_ATTEMPTS = 4;
// Overridable so tests can drive the retries without real-time waits.
const RETRY_DELAY_MS = Number(process.env.CLEAN_RETRY_DELAY_MS) || 2000;

/**
 * fetch, retrying 5xx responses and dropped connections with exponential
 * backoff. A 4xx comes back at once, since a bad key or request will not fix
 * itself. After the last attempt the 5xx response is returned, or the network
 * error thrown, so callers report it as they would without the retry.
 */
async function fetchWithRetry(url, init) {
    for (let attempt = 1; ; attempt++) {
        let failure;
        try {
            const response = await fetch(url, init);
            if (response.status < 500 || attempt >= MAX_ATTEMPTS) {
                return response;
            }
            failure = `${response.status} ${response.statusText}`;
            await response.body?.cancel();
        } catch (error) {
            if (attempt >= MAX_ATTEMPTS) {
                throw error;
            }
            failure = error.message;
        }
        const delay = RETRY_DELAY_MS * 2 ** (attempt - 1);
        console.warn(`${url} failed (${failure}); retry ${attempt}/${MAX_ATTEMPTS - 1} in ${delay}ms`);
        await new Promise((resolve) => setTimeout(resolve, delay));
    }
}

export async function clean(baseUrl = DEFAULT_BASE_URL, langsmithApiKey = DEFAULT_LANGSMITH_API_KEY) {
    try {
        await cleanStore(baseUrl, langsmithApiKey);
        await cleanAssistants(baseUrl, langsmithApiKey);
        await cleanThreads(baseUrl, langsmithApiKey);
    } catch (error) {
        console.error('Fatal error during cleanup:', error.message);
        throw error;
    }
}

async function cleanStore(baseUrl, langsmithApiKey) {
    const headers = { 'Content-Type': 'application/json' };
    if (langsmithApiKey) {
        headers['x-api-key'] = langsmithApiKey;
    }

    const searchUrl = `${baseUrl}/store/items/search`;
    const deleteUrl = `${baseUrl}/store/items`;
    let totalDeleted = 0;

    console.log('Starting Store cleanup...');

    while (true) {
        const searchResponse = await fetchWithRetry(searchUrl, {
            method: 'POST',
            headers,
            body: JSON.stringify({ namespace_prefix: ['benchmark'], limit: 1000 })
        });

        if (!searchResponse.ok) {
            throw new Error(`Store search request failed: ${searchResponse.status} ${searchResponse.statusText}`);
        }

        const result = await searchResponse.json();
        if (!Array.isArray(result?.items)) {
            throw new Error('Store search response did not contain an items array');
        }
        if (result.items.length === 0) {
            break;
        }

        console.log(`Found ${result.items.length} Store items to delete`);

        /** @type {Error[]} */
        const failures = [];
        totalDeleted += await forEachConcurrent(result.items, async (item) => {
            const deleteResponse = await fetch(deleteUrl, {
                method: 'DELETE',
                headers,
                body: JSON.stringify({ namespace: item.namespace, key: item.key })
            });
            if (!deleteResponse.ok) {
                failures.push(new Error(
                    `Failed to delete Store item ${item.namespace.join('.')}/${item.key}: ${deleteResponse.status} ${deleteResponse.statusText}`
                ));
                return false;
            }
            return true;
        });
        if (failures.length > 0) {
            throw failures[0];
        }
    }

    console.log(`Store cleanup completed. Total items deleted: ${totalDeleted}`);
}

async function cleanAssistants(baseUrl, langsmithApiKey) {
    const headers = { 'Content-Type': 'application/json' };
    if (langsmithApiKey) {
        headers['x-api-key'] = langsmithApiKey;
    }

    const searchUrl = `${baseUrl}/assistants/search`;
    let totalDeleted = 0;

    console.log('Starting assistant cleanup...');

    while (true) {
        // Get the next page of assistants
        console.log('Searching for assistants...');
        const searchResponse = await fetchWithRetry(searchUrl, {
            method: 'POST',
            headers,
            body: JSON.stringify({
                limit: 1000,
                metadata: {
                    created_by: 'benchmark' // NOTE: Super important to not clean up the assistants created by the system
                }
             })
        });

        if (!searchResponse.ok) {
            throw new Error(`Search request failed: ${searchResponse.status} ${searchResponse.statusText}`);
        }

        const assistants = await searchResponse.json();

        // If no assistants found, we're done
        if (!assistants || assistants.length === 0) {
            console.log('No more assistants found.');
            break;
        }

        console.log(`Found ${assistants.length} assistants to delete`);

        const deleted = await forEachConcurrent(assistants, async (assistant) => {
            try {
                const deleteResponse = await fetch(`${baseUrl}/assistants/${assistant.assistant_id}`, {
                    method: 'DELETE',
                    headers
                });
                if (!deleteResponse.ok) {
                    console.error(`Failed to delete assistant ${assistant.assistant_id}: ${deleteResponse.status} ${deleteResponse.statusText}`);
                    return false;
                }
                return true;
            } catch (deleteError) {
                console.error(`Error deleting assistant ${assistant.assistant_id}:`, deleteError.message);
                return false;
            }
        });
        totalDeleted += deleted;

        if (deleted === 0) {
            throw new Error(
                `Assistant cleanup stalled: ${assistants.length} assistants found, none deleted`
            );
        }

        console.log(`Deleted ${deleted} assistants in this batch`);
    }

    console.log(`Assistant cleanup completed. Total assistants deleted: ${totalDeleted}`);
}


async function cleanThreads(baseUrl, langsmithApiKey) {
    const headers = { 'Content-Type': 'application/json' };
    if (langsmithApiKey) {
        headers['x-api-key'] = langsmithApiKey;
    }

    const searchUrl = `${baseUrl}/threads/search`;
    let totalDeleted = 0;

    console.log('Starting thread cleanup...');

    while (true) {
        // Get the next page of threads
        console.log('Searching for threads...');
        const searchResponse = await fetchWithRetry(searchUrl, {
            method: 'POST',
            headers,
            body: JSON.stringify({
                limit: 1000,
                select: ['thread_id']
            })
        });

        if (!searchResponse.ok) {
            throw new Error(`Search request failed: ${searchResponse.status} ${searchResponse.statusText}`);
        }

        const threads = await searchResponse.json();

        // If no threads found, we're done
        if (!threads || threads.length === 0) {
            console.log('No more threads found.');
            break;
        }

        console.log(`Found ${threads.length} threads to delete`);

        const deleted = await forEachConcurrent(threads, async (thread) => {
            try {
                const deleteResponse = await fetch(`${baseUrl}/threads/${thread.thread_id}`, {
                    method: 'DELETE',
                    headers
                });
                if (!deleteResponse.ok) {
                    console.error(`Failed to delete thread ${thread.thread_id}: ${deleteResponse.status} ${deleteResponse.statusText}`);
                    return false;
                }
                return true;
            } catch (deleteError) {
                console.error(`Error deleting thread ${thread.thread_id}:`, deleteError.message);
                return false;
            }
        });
        totalDeleted += deleted;

        if (deleted === 0) {
            throw new Error(
                `Thread cleanup stalled: ${threads.length} threads found, none deleted`
            );
        }

        console.log(`Deleted ${deleted} threads in this batch`);
    }

    console.log(`Thread cleanup completed. Total threads deleted: ${totalDeleted}`);
}
