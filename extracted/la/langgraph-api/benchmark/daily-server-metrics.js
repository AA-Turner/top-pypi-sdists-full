/**
 * Attaches the deployment's CPU and worker job counts over a ramp run to its summary, keeping the raw series beside it.
 */

import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { DAILY_DEPLOYMENT_ID, getDeploymentMetrics } from './host-v2.js';
import { summarizeServerMetrics, summaryWindow } from './server-metrics.js';

/** The route returns no `replica_count` charts; the workers seen at the end of a run are in the summary's `serverCpus`. */
const DAILY_METRICS = 'worker_count,cpu_usage';

export async function attachServerMetrics(dir, { deploymentId, apiKey, fetchMetrics = getDeploymentMetrics }) {
  const name = readdirSync(dir).filter((file) => /^summary_.*\.json$/.test(file)).sort().at(-1);
  if (!name) return null;
  const summaryPath = path.join(dir, name);
  const summary = JSON.parse(readFileSync(summaryPath, 'utf8'));
  try {
    const window = summaryWindow(summary);
    if (!window) throw new Error('summary carries no start and end time');
    if (!apiKey) throw new Error('LANGSMITH_API_KEY is not set');
    const section = await fetchMetrics(deploymentId, apiKey, { ...window, metrics: DAILY_METRICS });
    writeFileSync(
      path.join(dir, name.replace(/^summary_/, 'server_metrics_')),
      `${JSON.stringify({ deploymentId, ...window, section }, null, 2)}\n`,
    );
    summary.serverMetrics = summarizeServerMetrics(section);
  } catch (error) {
    summary.serverMetricsError = error.message;
  }
  writeFileSync(summaryPath, `${JSON.stringify(summary, null, 2)}\n`);
  return summary;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  attachServerMetrics(process.cwd(), {
    deploymentId: process.env.DEPLOYMENT_ID || DAILY_DEPLOYMENT_ID,
    apiKey: process.env.LANGSMITH_API_KEY,
  })
    .then((summary) => {
      if (!summary) console.log('No ramp summary to attach server metrics to');
      else if (summary.serverMetricsError) console.warn(`Server metrics unavailable: ${summary.serverMetricsError}`);
      else console.log(`Server metrics attached for ${Object.keys(summary.serverMetrics.groups).join(', ')}`);
    })
    .catch((error) => console.warn(`Server metrics not attached: ${error.message}`));
}
