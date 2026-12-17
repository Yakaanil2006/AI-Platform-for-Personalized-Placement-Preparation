import {useEffect, useState} from 'react';
import {api, type Feedback} from './api';
import {CodingPrompt} from './CodingPrompt';
import {AnswerExplanation} from './AnswerExplanation';
import {AptitudeTopics} from './AptitudeTopics';
import {CodingTopics} from './CodingTopics';

type Question = {id: string; topic: string; prompt: string; choices: string[]; section?: string; difficulty?: string;
  origin?: 'senior' | 'syllabus'; source?: {title: string; sample: boolean} | null};
type Test = {id: string; kind: string; language?: string | null; questions: Question[]; results: Record<string, Feedback & {correct_choice?: number; selected_choice?: number; submitted_answer?: string}>; complete: boolean;
  adaptive_coding?: boolean; total_count?: number; needs_next?: boolean};

export function DynamicTests({kind}: {kind: 'coding' | 'aptitude' | 'communication'}) {
  const [tests, setTests] = useState<Test[]>([]);
  const [current, setCurrent] = useState<Test>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [count, setCount] = useState(10);
  const [aptitudeMode, setAptitudeMode] = useState("general");
  const [difficulty, setDifficulty] = useState("mixed");
  const [language, setLanguage] = useState("Python");
  useEffect(() => {
    let active = true;
    api<Test[]>('/tests').then(data => {
      if (active) {
        setTests(data);
        setCurrent(data.find(test => test.kind === kind && !test.complete));
      }
    }).catch(failure => {if (active) setError(failure.message);});
    return () => {active = false;};
  }, [kind]);
  async function run(action: () => Promise<void>) {
    setBusy(true); setError('');
    try {await action();} catch (failure) {setError(failure instanceof Error ? failure.message : 'Request failed.');}
    finally {setBusy(false);}
  }
  function update(test: Test) {
    setCurrent(test);
    setTests(previous => [test, ...previous.filter(item => item.id !== test.id)]);
  }
  async function advance(test: Test) {
    if (!test.needs_next) return;
    try {update(await api<Test>(`/tests/${test.id}/next`, 'POST'));}
    catch (failure) {
      throw new Error(`Your answer was saved. ${failure instanceof Error ? failure.message : 'The next question could not be generated.'} Use Generate next question to retry.`);
    }
  }
  return <>
    <section className="card"><h2>Start a new test</h2>
      <form onSubmit={event => {event.preventDefault(); void run(async () => update(await api<Test>('/tests', 'POST', {kind, count, language, aptitude_mode: aptitudeMode, difficulty, adaptive_coding: kind === 'coding'})));}}>
        <label>Number of questions<input type="number" min={1} max={50} required value={count} onChange={event => setCount(Number(event.target.value))}/></label>
        {kind === 'coding' && <label>Programming language<select value={language} onChange={event => setLanguage(event.target.value)} disabled={busy}>{['Python','Java','C++','JavaScript'].map(value => <option key={value}>{value}</option>)}</select></label>}
        {kind === 'aptitude' && <>
          <label>Test style<select value={aptitudeMode} onChange={event => setAptitudeMode(event.target.value)} disabled={busy}>
            <option value="general">General placement aptitude</option><option value="target">Target-role aptitude</option>
          </select></label>
          <label>Difficulty<select value={difficulty} onChange={event => setDifficulty(event.target.value)} disabled={busy}>
            <option value="mixed">Easy to hard</option><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
          </select></label>
        </>}
        <button disabled={busy}>{busy ? 'Working…' : 'Generate new test'}</button>
      </form>
      {kind === 'coding' ? <ul className="muted">
        <li>Choose 1–50 questions, delivered one at a time.</li>
        <li>Start at Medium difficulty.</li>
        <li>Scores of 80 or above raise difficulty.</li>
        <li>Scores of 50–79 keep the current difficulty.</li>
        <li>Scores below 50 lower difficulty.</li>
        <li>Relevant approved senior questions guide practice; otherwise questions use the DSA syllabus.</li>
      </ul> : kind === 'aptitude' ? <ul className="muted">
        <li>Choose 1–50 questions.</li>
        <li>Practice Quantitative Aptitude, Logical Reasoning, Verbal Ability, and Advanced Aptitude.</li>
        <li>Each new test varies the questions.</li>
        <li>Questions stay within the syllabus and your chosen difficulty.</li>
      </ul> : <ul className="muted">
        <li>Choose 1–50 questions.</li>
        <li>Practice emails, introductions, project explanations, teamwork, client communication, and presentations.</li>
        <li>Recent questions are avoided.</li>
        <li>Practice scenarios are available if AI generation repeats.</li>
      </ul>}
      {kind === 'aptitude' && <AptitudeTopics/>}
      {kind === 'coding' && <CodingTopics/>}
    </section>
    {error && <p className="error" role="alert">{error}</p>}
    {current && <section className="card"><h2>{current.total_count ?? current.questions.length}-question test{current.language ? " · " + current.language : ""}{current.adaptive_coding ? ' · Adaptive' : ''}</h2>
      <p role="status">{Object.keys(current.results).length} of {current.total_count ?? current.questions.length} answered{current.complete ? ' · Complete' : ''}</p>
      {current.complete && <p className="score">{Math.round(Object.values(current.results).reduce((total, result) => total + result.score, 0) / current.questions.length)}%</p>}
      {current.questions.map((question, index) => {
        const result = current.results[question.id];
        return <section className="result" key={question.id}>{question.section && <span className="pill">{question.section}</span>}<h3>Question {index + 1} · {question.topic}</h3><>{kind === 'coding' ? <CodingPrompt prompt={question.prompt}/> : <p className="preserve">{question.prompt}</p>}</>
          {question.difficulty && <p className="muted">Difficulty: <span className="capitalize">{question.difficulty}</span></p>}
          {question.origin && <p className="muted">{question.origin === 'senior' ? `Adapted from ${question.source?.sample ? 'a demo senior sample' : 'an approved senior experience'}: ${question.source?.title}` : 'Generated from the DSA syllabus'}</p>}
          {result ? <section className="assessment-feedback" aria-label={`Assessment result for question ${index + 1}`}>
            <header className="assessment-feedback-header"><div><h4>Assessment result</h4><p>Feedback on your answer</p></div><div className="assessment-feedback-score"><strong>{result.score}%</strong><span>Score</span></div></header>
            {kind === 'aptitude' ? <AnswerExplanation explanation={result.explanation} steps={result.steps}/> : <div className="assessment-feedback-section"><h5>Evaluation explanation</h5><p className="preserve">{result.explanation}</p></div>}
            {result.correct_choice != null && <div className="assessment-answer-review"><h5>Answer review</h5><p><strong>Your answer:</strong> {result.selected_choice != null ? `${String.fromCharCode(65 + result.selected_choice)}. ${question.choices[result.selected_choice]}` : 'Not recorded for this older attempt.'}</p>
              <p><strong>Correct answer:</strong> {String.fromCharCode(65 + result.correct_choice)}. {question.choices[result.correct_choice]}</p>
              <p>{result.selected_choice != null ? result.selected_choice === result.correct_choice ? 'Your selection is correct.' : 'Your selection is incorrect.' : ''}</p></div>}
            {!!result.strengths?.length && <div className="assessment-feedback-section"><h5>What you did well</h5><ul>{result.strengths.map((text, i) => <li key={i}>{text}</li>)}</ul></div>}
            {!!result.improvements?.length && <div className="assessment-feedback-section"><h5>Suggestions to improve</h5><ul>{result.improvements.map((text, i) => <li key={i}>{text}</li>)}</ul></div>}
            {kind === 'coding' && <p className="muted">Static code review: code is analyzed without execution.</p>}
            {result.submitted_answer && <details><summary>Your submitted code</summary><pre className="preserve">{result.submitted_answer}</pre></details>}
            {kind === 'aptitude' && result.selected_choice != null && <button className="secondary" disabled={busy}
              onClick={() => void run(async () => update(await api<Test>('/tests/' + current.id + '/questions/' + question.id + '/recheck', 'POST')))}>{busy ? 'Analyzing…' : 'Re-evaluate answer'}</button>}
            </section> :
          <form onSubmit={event => {
            event.preventDefault();
            const fields = Object.fromEntries(new FormData(event.currentTarget));
            const payload = kind === 'aptitude' ? {answers: {[question.id]: Number(fields.choice)}} : kind === 'coding' ? {...fields, language: current.language || language} : fields;
            void run(async () => {
              const evaluated = await api<Test>('/tests/' + current.id + '/questions/' + question.id + '/submit', 'POST', payload);
              update(evaluated);
              await advance(evaluated);
            });
          }}>
            {kind === 'aptitude' ? <fieldset><legend>Select your answer</legend>{question.choices.map((choice, i) =>
              <label className="radio" key={i}><input type="radio" name="choice" value={i} required disabled={busy}/>{String.fromCharCode(65 + i)}. {choice}</label>)}</fieldset> :
              <>
              <label>Your answer<textarea name="answer" required rows={6} maxLength={12000} disabled={busy}/></label></>}
            <button disabled={busy}>Submit answer</button>
          </form>}
        </section>;
      })}
      {current.needs_next && <button className="secondary" disabled={busy} onClick={() => void run(() => advance(current))}>{busy ? 'Generating…' : 'Generate next question'}</button>}
    </section>}
    <section className="card"><h2>Your tests</h2>
      {!tests.some(test => test.kind === kind) && <p className="muted">Your tests will appear here.</p>}
      {tests.filter(test => test.kind === kind).map((test, index) => <div className="list-row" key={test.id}>
        <span>Test {tests.filter(test => test.kind === kind).length - index} · {test.total_count ?? test.questions.length} questions · {test.complete ? 'Complete' : 'In progress'}</span>
        <button className="secondary" disabled={busy} onClick={() => setCurrent(test)}>Open test</button>
      </div>)}
    </section>
  </>;
}
