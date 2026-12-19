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
};

function EvidenceScreen() {
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams({
      medicine: "Nintedanib",
      outcome_id: "fvc_annual_rate",
    });

    async function loadEvidence() {
      try {
        const response = await fetch(`/api/evidence?${query}`, {
          signal: controller.signal,
        });
        if (!response.ok) {
          throw new Error(`Could not load evidence (HTTP ${response.status}).`);
        }
        const data: Comparison = await response.json();
        setComparison(data);
      } catch (cause) {
        if (!controller.signal.aborted) {
          setError(cause instanceof Error ? cause.message : "Could not load evidence.");
        }
      }
    }

    void loadEvidence();
    return () => controller.abort();
  }, []);

  return (
    <main>
      <header>
        <p className="brand">Axioma</p>
        <h1>Idiopathic pulmonary fibrosis</h1>
        <p>Nintedanib vs placebo · Annual rate of change in forced vital capacity</p>
      </header>

      {error && <p role="alert">{error}</p>}
      {!error && !comparison && <p role="status">Loading evidence…</p>}

      {comparison && (
        <>
          <p>{comparison.included.length} findings from {comparison.included_trial_ids.length} distinct trials</p>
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
                {comparison.included.map((result) => (
                  <tr key={result.result_id}>
                    <td>
                      {result.trial_ids.map((id) => (
                        <div key={id}>
                          <a href={`https://clinicaltrials.gov/study/${encodeURIComponent(id)}`}>{id}</a>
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
        </>
      )}
    </main>
  );
}

const root = document.getElementById("root");
if (!root) {
  throw new Error("Missing React root element.");
}
createRoot(root).render(<EvidenceScreen />);