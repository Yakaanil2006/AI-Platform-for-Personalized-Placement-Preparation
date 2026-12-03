export function AnswerExplanation({explanation, steps}: {explanation: string; steps?: string[]}) {
  const provided = steps?.filter(step => step.trim()) ?? [];
  // Older results have prose only. Separate sentences without changing their wording.
  const paragraphs = explanation.split(/\n\s*\n|\n/).map(text => text.trim()).filter(Boolean);
  const formatted = provided.length ? provided : paragraphs.length > 1 ? paragraphs
    : Array.from(new Intl.Segmenter('en', {granularity: 'sentence'}).segment(explanation), item => item.segment.trim()).filter(Boolean);
  return <section className="answer-explanation" aria-label="Step-by-step explanation">
    <h4>Step-by-step explanation</h4>
    <ol>{formatted.map((step, index) => <li key={index}><p>{step}</p></li>)}</ol>
    {provided.length > 0 && <p className="answer-conclusion"><strong>Conclusion</strong><br/>{explanation}</p>}
  </section>;
}
