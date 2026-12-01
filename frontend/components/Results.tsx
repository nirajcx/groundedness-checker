import { ChartNoAxesColumn, Check, CircleAlert, CircleX, Download, ListChecks } from "lucide-react";
import { useState } from "react";
import type { Evaluation, Verdict } from "../lib/api";

const styles = {
  SUPPORTED: {label: "Supported", tone: "supported", icon: Check},
  UNSUPPORTED: {label: "Unsupported", tone: "unsupported", icon: CircleAlert},
  CONTRADICTED: {label: "Contradicted", tone: "contradicted", icon: CircleX},
} as const;
const verdicts = Object.keys(styles) as Verdict[];

function exportJson(result: Evaluation) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = `groundcheck-${result.evaluation_id}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function Results({result}: {result: Evaluation | null}) {
  const [filter, setFilter] = useState<Verdict | "All">("All");
  const counts = result && {SUPPORTED: result.supported_count, UNSUPPORTED: result.unsupported_count, CONTRADICTED: result.contradicted_count};
  return <section aria-labelledby="results-title" className="results">
    <div className="section-heading"><h2 id="results-title"><ChartNoAxesColumn size={21}/>Evaluation results</h2>
      {result && <button className="secondary" onClick={() => exportJson(result)}><Download size={16}/>Export JSON</button>}
    </div>
    {!result || !counts ? <div className="empty"><div className="empty-icon"><ListChecks size={24}/></div>
      <h3>No evaluation yet</h3><p>Analyze an answer to see its score, claim verdicts, and reference evidence.</p></div> :
      <>
        <div className="summary surface"><div><span className="label">Groundedness score</span><strong className="score">{result.groundedness_score}%</strong></div>
          <div className="distribution"><div className="counts">{verdicts.map(v => <span key={v}><i className={styles[v].tone}/>{styles[v].label} <b>{counts[v]}</b></span>)}</div>
            <div className="bar" aria-hidden="true">{verdicts.map(v => <span key={v} className={styles[v].tone} style={{width: `${100 * counts[v] / result.total_claims}%`}}/>)}</div>
          </div></div>
        <div className="section-heading"><h3>Claim details <span className="muted">({result.total_claims})</span></h3>
          <label className="filter">Verdict <select value={filter} onChange={e => setFilter(e.target.value as typeof filter)}>
            <option value="All">All verdicts</option>{verdicts.map(v => <option key={v} value={v}>{styles[v].label}</option>)}</select></label></div>
        <div className="grid gap-3">{result.claims.map((claim, index) => {
          if (filter !== "All" && claim.verdict !== filter) return null;
          const {label, tone, icon: Icon} = styles[claim.verdict];
          return <article className="surface claim" key={index}><div className="flex items-center justify-between gap-2">
            <span className="label">Claim {index + 1}</span><span className={`badge ${tone}`}><Icon size={14}/>{label}</span></div>
            <h3 className="original">{claim.claim}</h3>
            <span className="label">{claim.verdict === "UNSUPPORTED" ? "Closest reference excerpt" : "Reference evidence"}</span>
            {claim.evidence ? <blockquote className="original">{claim.evidence}</blockquote> : <p>No matching excerpt.</p>}
            <p>{claim.explanation}</p></article>;
        })}</div>
        {filter !== "All" && counts[filter] === 0 && <p className="empty">No claims received this verdict.</p>}
      </>}
  </section>;
}
