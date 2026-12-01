"use client";

import { useEffect, useState, type FormEvent } from "react";
import { BookOpen, ChevronDown, Cpu, FileText, Layers2, LoaderCircle, MessageSquareText, RotateCcw, ScanLine, ShieldCheck } from "lucide-react";
import Results from "../components/Results";
import { analyze, getExamples, type Evaluation, type Example } from "../lib/api";

function TextInput({id, label, value, change, placeholder, disabled}: {
  id: string; label: string; value: string; change: (value: string) => void; placeholder: string; disabled: boolean;
}) {
  return <div className="editor"><div className="editor-title">
    <label htmlFor={id}>{id === "reference" ? <FileText size={17}/> : <MessageSquareText size={17}/>} {label}</label>
    <span>{Array.from(value).length.toLocaleString()} chars</span></div>
    <textarea id={id} value={value} onChange={e => change(e.target.value)} placeholder={placeholder} disabled={disabled}/></div>;
}

export default function Dashboard() {
  const [reference, setReference] = useState("");
  const [answer, setAnswer] = useState("");
  const [examples, setExamples] = useState<Example[]>([]);
  const [selected, setSelected] = useState("");
  const [examplesError, setExamplesError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Evaluation | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getExamples(controller.signal).then(setExamples).catch((err: Error) => {
      if (!controller.signal.aborted) setExamplesError(err.message);
    });
    return () => controller.abort();
  }, [attempt]);

  function updateInputs(ref: string, response: string, example = "") {
    setReference(ref); setAnswer(response); setSelected(example); setError(""); setResult(null);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (!reference.trim() || !answer.trim()) {
      setError("Enter both a reference document and an AI-generated answer."); return;
    }
    setBusy(true); setError(""); setResult(null);
    try { setResult(await analyze({reference_text: reference, answer_text: answer})); }
    catch (err) { setError(err instanceof Error ? err.message : "Evaluation failed. Try again."); }
    finally { setBusy(false); }
  }

  return <>
    <header className="masthead"><div className="wrap flex items-center justify-between gap-3">
      <div className="brand"><span className="logo"><ShieldCheck size={24}/></span>GroundCheck</div>
      <span className="engine"><Cpu size={15}/>Deterministic engine</span></div></header>
    <main className="wrap">
      <div className="intro"><h1>Evaluation workspace</h1><p>Claim-level AI groundedness evaluation.</p></div>
      <form className="surface" onSubmit={submit}>
        <div className="input-head"><div><h2><Layers2 size={21}/>Evaluation inputs</h2>
          <p>Compare an AI-generated answer with its source document.</p></div>
          <label className="example"><BookOpen size={16}/><span className="sr-only">Load example</span>
            <select disabled={busy || !examples.length} value={selected} onChange={e => {
              const item = examples.find(x => x.id === e.target.value);
              if (item) updateInputs(item.reference_text, item.answer_text, item.id);
            }}><option value="" disabled>Load example</option>{examples.map(e => <option key={e.id} value={e.id}>{e.id.split("-").slice(1).join(" ")}</option>)}</select>
            <ChevronDown size={14}/></label></div>
        {examplesError && <div className="notice" role="alert">Examples unavailable. {examplesError} <button type="button" onClick={() => {setExamplesError(""); setAttempt(x => x + 1);}}>Retry</button></div>}
        <div className="editors"><TextInput id="reference" label="Reference document" value={reference} change={v => updateInputs(v, answer)} disabled={busy} placeholder="Paste the policy or source text here…"/>
          <TextInput id="answer" label="AI-generated answer" value={answer} change={v => updateInputs(reference, v)} disabled={busy} placeholder="Paste the answer you want to evaluate…"/></div>
        {error && <p role="alert" className="notice">{error}</p>}
        <div className="actions"><button type="submit" className="primary" disabled={busy}>{busy ? <LoaderCircle size={17} className="animate-spin"/> : <ScanLine size={17}/>}
          {busy ? "Analyzing…" : "Analyze Answer"}</button>
          <button type="button" className="reset" disabled={busy} onClick={() => updateInputs("", "")}><RotateCcw size={15}/>Reset</button></div>
      </form>
      <div role="status" className="sr-only">{busy ? "Analyzing answer" : result ? `Evaluation complete. Score ${result.groundedness_score}%.` : ""}</div>
      <Results key={result?.evaluation_id || "empty"} result={result}/>
    </main>
  </>;
}
