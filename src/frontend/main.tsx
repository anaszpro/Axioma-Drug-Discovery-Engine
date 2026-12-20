import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";

type EvidenceResult = {
  result_id: string;
  trial_ids: string[];
  effect_estimate: number;
  unit: string | null;
  follow_up_weeks: number;
  confidence_level_percent: number | null;
  ci_lower: number | null;
  ci_upper: number | null;
  publication_title: string;
  publication_url: string;
  source_location: string;
};

type Comparison = {
  included: EvidenceResult[];
  included_trial_ids: string[];
  removed: (EvidenceResult & { removal_reason: string })[];
};

type LoadResult =
  | { trialId: string; comparison: Comparison; error?: never }
  | { trialId: string; error: string; comparison?: never };

const TRIAL_NAMES: Record<string, string> = {
  NCT01335464: "INPULSIS-1",
  NCT01335477: "INPULSIS-2",
};

function EvidenceScreen() {
    const [appVersion, setAppVersion] = useState("Loading…");
  const [excludedTrialId, setExcludedTrialId] = useState("");
  const [loaded, setLoaded] = useState<LoadResult | null>(null);
  const current = loaded?.trialId === excludedTrialId ? loaded : null;
  const comparison = current?.comparison;
  const error = current?.error;

  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams({
      medicine: "Nintedanib",
      outcome_id: "fvc_annual_rate",
    });
    if (excludedTrialId) {
      query.set("excluded_trial_id", excludedTrialId);
    }

    async function loadEvidence() {
      try {
        const response = await fetch(`/api/evidence?${query}`, {
          signal: controller.signal,
        });
        if (!response.ok) {
          throw new Error(`Could not load evidence (HTTP ${response.status}).`);
        }
        const data: Comparison = await response.json();
        if (!controller.signal.aborted) {
          setLoaded({ trialId: excludedTrialId, comparison: data });
        }
      } catch (cause) {
        if (!controller.signal.aborted) {
          setLoaded({
            trialId: excludedTrialId,
            error: cause instanceof Error ? cause.message : "Could not load evidence.",
          });
        }
      }
    }

    void loadEvidence();
    return () => controller.abort();
  }, [excludedTrialId]);
  useEffect(() => {
    const controller = new AbortController();

    async function loadVersion() {
      try {
        const response = await fetch("/api/version", { signal: controller.signal });
        if (!response.ok) {
          throw new Error("Version endpoint unavailable.");
        }
        const data: { version: string } = await response.json();
        if (!controller.signal.aborted) {
          setAppVersion(data.version);
        }
      } catch {
        if (!controller.signal.aborted) {
          setAppVersion("Unavailable");
        }
      }
    }

    void loadVersion();
    return () => controller.abort();
  }, []);

  return (
    <main>
      <header>
        <p className="brand">Axioma</p>
        <h1>Idiopathic pulmonary fibrosis</h1>
        <p>Nintedanib vs placebo · Annual rate of change in forced vital capacity</p>
      </header>

      <div className="trial-controls">
        <label htmlFor="excluded-trial">Set aside a trial</label>
        <select
          id="excluded-trial"
          value={excludedTrialId}
          onChange={(event) => setExcludedTrialId(event.target.value)}
        >
          <option value="">No trial set aside</option>
          {Object.entries(TRIAL_NAMES).map(([id, name]) => (
            <option key={id} value={id}>{name}</option>
          ))}
        </select>
        <button type="button" disabled={!excludedTrialId} onClick={() => setExcludedTrialId("")}>
          Undo exclusion
        </button>
      </div>

      {error && <p role="alert">{error}</p>}
      {!error && !comparison && <p role="status">Loading evidence…</p>}

      {comparison && (
        <>
          <p role="status">
            {comparison.included.length} {comparison.included.length === 1 ? "finding" : "findings"}
            {" from "}
            {comparison.included_trial_ids.length} distinct {comparison.included_trial_ids.length === 1 ? "trial" : "trials"}
          </p>
          <div className="results">
            <table>
              <thead>
                <tr>
                  <th scope="col">Underlying trials</th>
                  <th scope="col">Difference vs placebo</th>
                  <th scope="col">Confidence interval</th>
                  <th scope="col">Publication</th>
                </tr>
              </thead>
              <tbody>
                {comparison.included.length === 0 && (
                  <tr><td colSpan={4}>No findings remain for this outcome.</td></tr>
                )}
                {comparison.included.map((result) => (
                  <tr key={result.result_id}>
                    <td>
                      {result.trial_ids.map((id) => (
                        <div key={id}>
                          <a href={`https://clinicaltrials.gov/study/${encodeURIComponent(id)}`}>{TRIAL_NAMES[id] ?? id}</a>
                        </div>
                      ))}
                    </td>
                    <td>
                      {result.effect_estimate} {result.unit}
                      <small>{result.follow_up_weeks} weeks of follow-up</small>
                    </td>
                    <td>
                      {result.ci_lower !== null && result.ci_upper !== null
                        ? `${result.confidence_level_percent}% CI ${result.ci_lower} to ${result.ci_upper}`
                        : "Unavailable"}
                    </td>
                    <td>
                      <a href={result.publication_url}>{result.publication_title}</a>
                      <small>{result.source_location}</small>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {comparison.removed.length > 0 && (
            <section aria-labelledby="removed-findings">
              <h2 id="removed-findings">Removed findings</h2>
              <ul>
                {comparison.removed.map((result) => (
                  <li key={result.result_id}>
                    <strong>{result.trial_ids.map((id) => TRIAL_NAMES[id] ?? id).join(" + ")}</strong>
                    {" · "}
                    <a href={result.publication_url}>{result.publication_title}</a>
                    <small>{result.source_location} · {result.removal_reason}</small>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
            <footer><small>App Version: {appVersion}</small></footer>
    </main>
  );
}

const root = document.getElementById("root");
if (!root) {
  throw new Error("Missing React root element.");
}
createRoot(root).render(<EvidenceScreen />);