import React, {useEffect, useId, useState, type FormEvent, type ReactNode} from 'react';
import {createRoot} from 'react-dom/client';
import {LayoutGrid, Target as TargetIcon, Code2, ListChecks, MessageSquareText, AudioLines, BookOpenText, CalendarDays, ChartNoAxesCombined, UserRound, LogOut, BriefcaseBusiness, Menu, Check, Upload, GraduationCap, Search, ShieldCheck, Eye, EyeOff, ArrowUpRight} from 'lucide-react';
import {api, type Experience, type Gap, type Interview, type Report, type Roadmap, type SearchResult, type Source, type User} from './api';
import './styles.css';
import {DynamicTests} from './DynamicTests';
import {InterviewAnswer} from './InterviewAnswer';
import {waitForServer} from './serverStartup';
import {StructuredContent} from './StructuredContent';
import {AnswerExplanation} from './AnswerExplanation';
import {authPayload, usernameError} from './usernameValidation';

const navigation = [
  ['overview', 'Overview', LayoutGrid], ['target', 'Resume & target', TargetIcon], ['skills', 'Skill gaps', ShieldCheck], ['coding', 'Coding', Code2],
  ['aptitude', 'Aptitude', ListChecks], ['communication', 'Communication', MessageSquareText],
  ['interview', 'Mock interview', AudioLines], ['experiences', 'Interview experiences', BookOpenText],
  ['roadmap', 'Learning roadmap', CalendarDays], ['report', 'Readiness report', ChartNoAxesCombined],
  ['profile', 'Profile', UserRound],
] as const;
type Page = typeof navigation[number][0];

function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function run(action: () => Promise<void>) {
    setBusy(true); setError('');
    try {await action();} catch (failure) {setError(failure instanceof Error ? failure.message : 'Something went wrong.');}
    finally {setBusy(false);}
  }
  return {run, busy, error, clearError: () => setError('')};
}

function useLoad<T>(path: string | null) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(Boolean(path));
  useEffect(() => {
    let active = true;
    setLoading(Boolean(path)); setError(''); setData(undefined);
    if (path) api<T>(path).then(value => {if (active) setData(value);})
      .catch(failure => {if (active) setError(failure.message);})
      .finally(() => {if (active) setLoading(false);});
    return () => {active = false;};
  }, [path]);
  return {data, setData, error, loading};
}

function values(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget));
}

function Alert({text}: {text?: string}) {return text ? <p role="alert" className="error">{text}</p> : null;}
function Card({title, children, className = ''}: {title?: string; children: ReactNode; className?: string}) {
  return <section className={'card ' + className}>{title && <h2>{title}</h2>}{children}</section>;
}
function Pill({children}: {children: ReactNode}) {return <span className="pill">{children}</span>;}
function List({items}: {items?: string[]}) {return items?.length ? <ul>{items.map((item, i) => <li key={i}>{item}</li>)}</ul> : null;}
function Logo({compact = false}: {compact?: boolean}) {return <div className="logo"><span><GraduationCap size={23}/></span><strong>{compact ? 'AI Placement Prep' : 'An Intelligent AI Platform for Personalized Placement Preparation'}</strong></div>;}
function Loading({show}: {show: boolean}) {return show ? <p role="status" className="muted">Loading…</p> : null;}

function Auth({onUser}: {onUser: (user: User) => void}) {
  const [register, setRegister] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [usernameIssue, setUsernameIssue] = useState('');
  const action = useAction();
  return <main className="auth"><div className="auth-intro"><Logo/><div className="auth-story"><p className="eyebrow">Your placement workspace</p><h1>Prepare for the role<br/> you want</h1><p>Understand your skill gaps, practice with an adaptive AI coach, and learn from senior interview experiences.</p>
      <div className="preparation-outline"><p>Your preparation, connected</p><ol>
        <li><span>01</span><div><strong>Start with your resume</strong><p>Match your skills to the role you’re working toward.</p></div></li>
        <li><span>02</span><div><strong>Make room for practice</strong><p>Coding, aptitude, communication, and mock interviews.</p></div></li>
        <li><span>03</span><div><strong>See where you stand</strong><p>A learning roadmap and readiness report built from your progress.</p></div></li>
      </ol></div></div><p className="auth-footnote">A focused space for your next step</p></div>
    <div className="auth-form"><Card title={register ? 'Create your account' : 'Sign in'}>
      <p className="auth-caption">{register ? 'Set up your placement preparation workspace.' : 'Continue your placement preparation.'}</p>
      <form onSubmit={event => {const payload = values(event); const issue = usernameError(String(payload.username || ''), register); setUsernameIssue(issue); if (issue) return; payload.username = String(payload.username).trim(); void action.run(async () => onUser(await api<User>('/auth/' + (register ? 'register' : 'login'), 'POST', authPayload(payload, register))));}}>
        {register && <label>Name<input name="name" autoComplete="name" placeholder="Enter your full name" required maxLength={100}/></label>}
        <label>Username<input name="username" type="text" autoComplete="username" placeholder={register ? 'Choose a username' : 'Enter your username'} maxLength={register ? 50 : 254} required aria-invalid={Boolean(usernameIssue)} aria-describedby={usernameIssue ? 'auth-username-error' : undefined}
          onBlur={event => setUsernameIssue(usernameError(event.currentTarget.value, register))}
          onChange={event => {if (usernameIssue) setUsernameIssue(usernameError(event.currentTarget.value, register));}}
          onInvalid={event => {event.preventDefault(); setUsernameIssue(usernameError(event.currentTarget.value, register) || 'Enter your username.'); event.currentTarget.focus();}}/></label>
        {usernameIssue && <p id="auth-username-error" className="error" role="alert">{usernameIssue}</p>}
        {register && <p className="muted">Use 3–50 letters, numbers, dots, underscores or hyphens; start with a letter or number.</p>}
        <label htmlFor="auth-password">Password</label>
        <div className="password-field"><input id="auth-password" name="password" type={showPassword ? 'text' : 'password'} autoComplete={register ? 'new-password' : 'current-password'} placeholder={register ? 'Create a password (at least 8 characters)' : 'Enter your password'} minLength={8} maxLength={128} required/>
          <button type="button" aria-label={showPassword ? 'Hide password' : 'Show password'} title={showPassword ? 'Hide password' : 'Show password'} aria-controls="auth-password" aria-pressed={showPassword} onClick={() => setShowPassword(value => !value)}>{showPassword ? <EyeOff size={20} aria-hidden="true"/> : <Eye size={20} aria-hidden="true"/>}</button></div>
        {register && <label>Account type<select name="role"><option value="student">Student preparing for placements</option><option value="senior">Senior sharing experiences</option></select></label>}
        <Alert text={action.error}/><button disabled={action.busy}>{action.busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
      </form>
      <button className={!register && action.error === 'No account found for this username. Please create an account.' ? 'secondary' : 'text-button'} onClick={() => {setRegister(!register); setShowPassword(false); setUsernameIssue(''); action.clearError();}}>{register ? 'Already have an account? Sign in' : action.error === 'No account found for this username. Please create an account.' ? 'Create account' : 'New here? Create an account'}</button>
    </Card></div></main>;
}

function Dashboard({user, navigate}: {user: User; navigate: (page: Page) => void}) {
  const {data, error} = useLoad<Report>(user.target?.id ? '/reports/latest' : null);
  const name = user.name.split(' ')[0];
  return <>
    <section className="hero"><div><span className="hero-label">Your preparation overview</span><h1>{name}’s next chapter</h1>
      <p>{user.target?.id ? `Preparing for ${user.target.role} at ${user.target.company}. Keep building evidence for your readiness report.` : 'Upload your resume and add a target role to get a preparation plan that reflects your skills.'}</p>
      <button onClick={() => navigate(user.target?.id ? 'roadmap' : 'target')}>{user.target?.id ? 'View learning roadmap' : 'Set up your target'}<ArrowUpRight aria-hidden="true"/></button></div>
      <aside className="preparation-progress" aria-label="Preparation evidence"><span>Preparation evidence</span><strong>{data?.coverage ?? 0}<span> / 5</span></strong><p>Readiness components available</p><div className="evidence-track" aria-hidden="true">{Array.from({length: 5}, (_, i) => <span key={i} data-complete={i < (data?.coverage ?? 0)}/>)}</div><span>Built from your preparation</span></aside>
    </section>
    <Alert text={error}/>
    <div className="stats">
      <Card><p>Target company</p><strong>{user.target?.company || 'Set a target'}</strong></Card>
      <Card><p>Readiness components</p><strong>{data?.coverage ?? 0} <span className="stat-unit">/ 5</span></strong></Card>
      <Card><p>Readiness score</p><strong>{data?.score == null ? 'Pending' : data.score + '%'}</strong></Card>
    </div>
    <Card title="Continue preparing"><div className="quick-links">
      {([['coding', Code2, 'Coding practice'], ['interview', AudioLines, 'Mock interview'], ['experiences', BookOpenText, 'Senior experiences'], ['report', ChartNoAxesCombined, 'Readiness report']] as const).map(([page, Icon, label]) =>
        <button className="secondary" key={page} onClick={() => navigate(page)}><Icon size={19}/>{label}</button>)}
    </div></Card>
  </>;
}

function Gaps({gaps, onVerify, busy = false}: {gaps?: Gap[]; onVerify?: (topic: string) => void; busy?: boolean}) {
  if (!gaps?.length) return <p className="muted">No skill requirements to compare yet.</p>;
  return <div className="table-wrap"><table><thead><tr><th>Skill</th><th>Requirement</th><th>Evidence</th><th>Score</th>{onVerify && <th>Verification</th>}</tr></thead>
    <tbody>{gaps.map(gap => <tr key={gap.topic}><td>{gap.topic}</td><td>{gap.required ? 'Required' : 'Preferred'}</td><td><Pill>{gap.status}</Pill></td><td>{gap.score ?? '—'}</td>{onVerify && <td><button className="secondary skill-verify-button" disabled={busy} aria-label={`Verify ${gap.topic}`} onClick={() => onVerify(gap.topic)}>{gap.score == null ? 'Verify skill' : 'Verify again'}</button></td>}</tr>)}</tbody></table></div>;
}

function TargetSetup({user, refresh, navigate}: {user: User; refresh: () => Promise<void>; navigate: (page: Page) => void}) {
  const upload = useAction();
  const [resumeUploadAccepted, setResumeUploadAccepted] = useState(false);
  const target = useAction();
  const previousResumeAfterFailure = Boolean(upload.error && !resumeUploadAccepted && user.resume);
  return <><div className="columns">
    <Card title="Resume analysis"><form onSubmit={event => {
      event.preventDefault(); const form = new FormData(event.currentTarget);
      setResumeUploadAccepted(false);
      void upload.run(async () => {await api('/resumes', 'POST', form); setResumeUploadAccepted(true); await refresh();});
    }}>
      <label>Resume PDF<input type="file" name="file" accept="application/pdf,.pdf" required/></label>
      <p className="muted">Text-based PDF, up to 5 MB. Scanned or image-only PDFs are not supported.</p>
      <Alert text={upload.error ? resumeUploadAccepted
        ? 'Your new resume was saved, but the page could not refresh. Reload the page to view its analysis.'
        : `${upload.error}${previousResumeAfterFailure ? ' The new upload failed. Your previously saved resume remains unchanged.' : ''}` : ''}/>
      <button disabled={upload.busy}><Upload size={17}/>{upload.busy ? 'Analyzing…' : 'Analyze resume'}</button>
    </form>
      {user.resume && <div className="result"><h3>{previousResumeAfterFailure ? 'Previously saved resume analysis' : 'Saved resume analysis'}</h3>
        {previousResumeAfterFailure && <p className="muted">The results below belong to your previously saved resume, not the file that failed to upload.</p>}
        <h4>Extracted skills</h4><div className="tags">{user.resume.skills.map(skill => <Pill key={skill}>{skill}</Pill>)}</div>
        {!user.resume.skills.length && <p className="muted">No skills extracted.</p>}
        {(['education', 'projects', 'experience', 'certifications'] as const).map(key => user.resume?.[key].length ? <div key={key}><h3 className="capitalize">{key}</h3><List items={user.resume[key]}/></div> : null)}
        {user.resume.cgpa != null && <p>CGPA {user.resume.cgpa}</p>}</div>}
    </Card>
    <Card title="Target job"><form onSubmit={event => {const payload = values(event); void target.run(async () => {await api('/job-descriptions', 'POST', payload); await refresh();});}}>
      <label>Company<input name="company" defaultValue={user.target?.company} required maxLength={100} placeholder="Amazon"/></label>
      <label>Role<input name="role" defaultValue={user.target?.role} required maxLength={100} placeholder="Software Development Engineer"/></label>
      <label>Job description<textarea name="description" defaultValue={user.target?.description} required rows={5} maxLength={12000} placeholder="Paste requirements and responsibilities here"/></label>
      {user.target?.id && <p className="muted">Saving creates a new target with fresh preparation progress.</p>}
      <Alert text={target.error}/><button disabled={target.busy}>{target.busy ? 'Analyzing…' : 'Save target'}</button>
    </form>{user.target?.analysis && <div className="result"><h3>Responsibilities</h3><List items={user.target.analysis.responsibilities}/>{!user.target.analysis.responsibilities.length && <p className="muted">No responsibilities extracted.</p>}</div>}</Card>
    </div>{user.target?.id && <div className="target-skills-link"><p>Review your skill gaps and verify individual skills in a focused mock interview.</p><button className="secondary" onClick={() => navigate('skills')}>View skill gaps<ArrowUpRight aria-hidden="true"/></button></div>}</>;
}

function SkillGaps({user}: {user: User}) {
  const skills = useLoad<Gap[]>('/skill-gaps');
  const verification = useLoad<Interview | null>('/skill-gaps/verification');
  const action = useAction();
  const session = verification.data;
  const question = session?.question;
  async function start(topic: string) {
    verification.setData(await api<Interview>('/skill-gaps/verify', 'POST', {topic}));
    window.scrollTo(0, 0);
  }
  return <>
    <p className="muted">Choose a skill to verify with a three-question mock interview. Type or speak your answers. Once complete, the average score updates that skill: 70% or higher is evidenced; below 70% needs practice.</p>
    <Alert text={skills.error || verification.error || action.error}/>
    <Loading show={skills.loading || verification.loading}/>
    {session && <Card title={`Skill verification · ${session.focus_skill}`}>
      {question ? <>
        <p role="status">Question {session.turns.length + 1} of {session.question_count ?? 3} · Skill status updates after completion</p>
        <div className="tags"><Pill>{session.focus_skill}</Pill><Pill>{question.difficulty}</Pill></div><StructuredContent text={question.prompt} className="interview-prompt"/>
        <form key={question.id} onSubmit={event => {const payload = values(event); void action.run(async () => {
          verification.setData(await api<Interview>(`/interviews/${session.id}/answer`, 'POST', {...payload, question_id: question.id}));
          skills.setData(await api<Gap[]>('/skill-gaps'));
        });}}><InterviewAnswer key={question.id} busy={action.busy}/></form>
      </> : <><p className="score">{session.score}%</p><p>Verification complete · {session.score != null && session.score >= 70 ? 'Evidenced' : 'Needs practice'}. Your skill gaps and readiness report now reflect this assessment.</p>
        <button className="secondary" disabled={action.busy} onClick={() => void action.run(() => start(session.focus_skill!))}>Verify again</button></>}
    </Card>}
    {!!session?.turns.length && <SkillSessionReview key={session.id} session={session}/>}
    <Card title="Your skills"><Gaps gaps={skills.data} busy={action.busy || skills.loading || verification.loading} onVerify={topic => void action.run(() => start(topic))}/>
      <div className="skill-gap-actions"><button className="secondary" disabled={action.busy} onClick={() => void action.run(async () => skills.setData(await api<Gap[]>('/skill-gaps')))}>Refresh skills</button>
      {user.resume && <button className="secondary" disabled={action.busy} onClick={() => void action.run(async () => skills.setData(await api<Gap[]>('/preparation/analyze', 'POST')))}>Reanalyze profile</button>}</div>
    </Card>
  </>;
}

function SkillSessionReview({session}: {session: Interview}) {
  const [visible, setVisible] = useState(true);
  const sessionReviewId = useId();
  return <Card>
    <header className="session-review-header"><h2>Questions and answers · {session.focus_skill}</h2>
      <button type="button" className="secondary" aria-expanded={visible} aria-controls={sessionReviewId}
        aria-label={`${visible ? 'Hide' : 'Show'} complete ${session.focus_skill} verification session`}
        onClick={() => setVisible(value => !value)}>{visible ? 'Hide' : 'Show'}</button>
    </header>
    <div id={sessionReviewId} hidden={!visible}>
      {session.turns.map((turn, index) => <InterviewReview key={turn.question.id} turn={turn} number={index + 1} collapsible={false}/>)}
    </div>
  </Card>;
}

function InterviewReview({turn, number, collapsible = true}: {turn: Interview['turns'][number]; number: number; collapsible?: boolean}) {
  const feedback = turn.feedback;
  const [visible, setVisible] = useState(true);
  const reviewId = useId();
  return <section className="assessment-feedback interview-review" aria-label={`Question ${number} answer review`}>
    <header className="assessment-feedback-header"><div><h4>Question {number} result</h4><p>{turn.question.topic} · Answer review</p></div><div className="assessment-feedback-score"><strong>{feedback.score}%</strong><span>Score</span></div>
      {collapsible && <button type="button" className="secondary review-toggle" aria-expanded={visible} aria-controls={reviewId}
        aria-label={`${visible ? 'Hide' : 'Show'} complete review for question ${number}: ${turn.question.topic}`}
        onClick={() => setVisible(value => !value)}>{visible ? 'Hide' : 'Show'}</button>}
    </header>
    <div id={reviewId} hidden={collapsible && !visible}>
    <div className="assessment-feedback-section"><h5>Question reviewed</h5><StructuredContent text={turn.question.prompt}/></div>
    <div className="assessment-feedback-section"><h5>Your submitted answer</h5><p className="preserve">{turn.answer}</p></div>
    <AnswerExplanation explanation={feedback.explanation} steps={feedback.steps}/>
    {!!feedback.strengths?.length && <div className="assessment-feedback-section"><h5>What you did well</h5><List items={feedback.strengths}/></div>}
    {!!feedback.improvements?.length && <div className="assessment-feedback-section"><h5>What to improve</h5><List items={feedback.improvements}/></div>}
    {(feedback.sample_sections?.length || feedback.sample_answer) ? <div className="sample-answer"><h5>Sample answer</h5><p className="muted">A reference approach to compare with your response</p>
      {feedback.sample_sections?.length ? feedback.sample_sections.map((section, index) => <section className="sample-answer-section" key={index}><h4>{section.title.replace(/:$/, '')}</h4><StructuredContent text={section.content}/></section>) : <StructuredContent text={feedback.sample_answer!}/>}</div> : null}
    </div>
  </section>;
}

function StudentGuidance({answer}: {answer: string}) {
  const blocks = answer.split(/\n\s*\n/).filter(Boolean);
  return <div className="student-guidance">{blocks.map((block, index) => {
    const lines = block.split('\n');
    return <div key={index}>{lines.map((line, number) => {
      const heading = line.match(/^#{1,6}\s+(.+)/);
      if (heading) return <h3 key={number}>{heading[1].replace(/\*\*/g, '')}</h3>;
      const bullet = line.match(/^\s*(?:[-*]|\d+[.)])\s+(.+)/);
      if (bullet) return <p className="guidance-item" key={number}>• {bullet[1].replace(/\*\*/g, '')}</p>;
      return line.trim() ? <p key={number}>{line.replace(/\*\*/g, '')}</p> : null;
    })}</div>;
  })}</div>;
}

function SourceLinks({sources, onOpen}: {sources: Source[]; onOpen: (id: string) => void}) {
  const unique = sources.filter((source, index) => sources.findIndex(item => item.id === source.id) === index);
  return <details className="sources"><summary>Sources ({unique.length})</summary>{unique.map(source =>
    <div key={source.id}>{source.url
        ? <a className="text-button" href={source.url} target="_blank" rel="noopener noreferrer">[{sources.findIndex(item => item.id === source.id) + 1}] {source.title}</a>
        : <button className="text-button" onClick={() => onOpen(source.id)}>{source.title}</button>}
      {source.category && <Pill>{source.category}</Pill>}
      {source.publisher && <p className="muted">{source.publisher}{source.available === false ? ' · Link only — page unavailable' : ''}</p>}
      {source.scope && <p className="muted">{source.scope}</p>}
      {source.fetched_at && <p className="muted">Retrieved {new Date(source.fetched_at).toLocaleDateString()}</p>}
      {source.sample && <Pill>Demo sample</Pill>}</div>)}</details>;

}

function ExperienceDetails({id, close}: {id: string; close: () => void}) {
  const {data, error, loading} = useLoad<Experience>('/experiences/' + id);
  return <Card title="Source experience"><button className="secondary" onClick={close}>Close source</button><Loading show={loading}/><Alert text={error}/>
    {data && <><h3>{data.title}</h3><p>{data.company} · {data.role}</p>{data.sample && <Pill>Demo sample</Pill>}<p>{data.process}</p><h3>Rounds</h3><List items={data.rounds}/><h3>Questions</h3><List items={data.questions}/><p>{data.tips}</p></>}
  </Card>;
}

function Experiences({user}: {user: User}) {
  const {data, setData, loading, error} = useLoad<Experience[]>(user.role === 'student' ? null : '/experiences');
  const search = useAction();
  const submit = useAction();
  const review = useAction();
  const [result, setResult] = useState<SearchResult>();
  const [source, setSource] = useState<string>();
  const [status, setStatus] = useState('');
  return <>
    {user.role === 'student' && <Card title="Search interview experiences"><form onSubmit={event => {
      const fields = values(event);
      void search.run(async () => {setSource(undefined); setResult(await api('/experiences/search?' + new URLSearchParams(fields as Record<string, string>)));});
    }}>
      <div className="columns"><label>Company<input name="company" defaultValue={user.target?.company || (user.demo ? 'Amazon' : '')} required maxLength={100}/></label><label>Role<input name="role" defaultValue={user.target?.role || (user.demo ? 'Software Development Engineer' : '')} required maxLength={100}/></label></div>
      <label>What would you like to know?<input name="q" required maxLength={1000} placeholder="What tree traversal questions came up?"/></label>
      <Alert text={search.error}/><button disabled={search.busy}><Search size={17}/>{search.busy ? 'Searching…' : 'Search experiences'}</button>
    </form>
      {result && <div className="result">{result.public_fallback && <p className="muted">No approved senior submissions matched. This guidance uses public references with their stated scope.</p>}
      {result.public_fallback && result.public_search_enabled === false && <p className="muted">Live public search is not configured. Only available employer guidance and candidate/community reports are shown.</p>}
      <StudentGuidance answer={result.answer}/><SourceLinks sources={result.public_fallback ? result.sources : result.citations.map(i => result.sources[i - 1]).filter(Boolean)} onOpen={setSource}/></div>}
    </Card>}
    {user.role === 'senior' && <Card title="Share an interview experience"><form onSubmit={event => {
      const form = event.currentTarget;
      const payload = values(event);
      for (const key of ['rounds','questions','topics']) {
        (payload as Record<string, unknown>)[key] = String(payload[key]).split('\n').map(value => value.trim()).filter(Boolean);
      }
      void submit.run(async () => {const entry = await api<Experience>('/experiences','POST',payload); setData([entry, ...(data || [])]); form.reset(); setStatus('Experience submitted for review.');});
    }}>
      <div className="columns"><label>Company<input name="company" required maxLength={100}/></label><label>Role<input name="role" required maxLength={100}/></label></div>
      <label>Title<input name="title" required maxLength={100}/></label><label>Recruitment process<textarea name="process" required minLength={10} maxLength={4000}/></label>
      <div className="columns">{['rounds','questions','topics'].map(key => <label key={key} className="capitalize">{key} (one per line, up to 100)<textarea name={key} required rows={3}/></label>)}</div>
      <label>Difficulty<select name="difficulty"><option>medium</option><option>easy</option><option>hard</option></select></label>
      <label>Preparation tips<textarea name="tips" maxLength={2000}/></label><Alert text={submit.error}/>
      <button disabled={submit.busy}>Submit for review</button><p role="status">{status}</p>
    </form></Card>}
    {source && <ExperienceDetails id={source} close={() => setSource(undefined)}/>}
    {user.role !== 'student' && <Card title={['moderator', 'administrator'].includes(user.role) ? 'Pending moderation' : user.role === 'senior' ? 'Your submissions' : 'Approved experiences'}>
      <Loading show={loading}/><Alert text={error || review.error}/>
      {!loading && !data?.length && <p className="muted">No experiences to display.</p>}
      {data?.map(item => <div className="list-row" key={item.id}><div><button className="text-button" onClick={() => setSource(item.id)}>{item.title}</button><p>{item.company} · {item.role}</p></div>
        <Pill>{item.sample ? 'Demo sample' : item.status}</Pill>
        {['moderator', 'administrator'].includes(user.role) && (['approved', 'rejected'] as const).map(status => <button className="secondary" key={status} disabled={review.busy} onClick={() => void review.run(async () => {
          await api('/experiences/' + item.id + '/review', 'PATCH', {status}); setData(data.filter(row => row.id !== item.id)); setSource(undefined);
        })}>{status === 'approved' ? 'Approve' : 'Reject'}</button>)}
      </div>)}
    </Card>}
  </>;
}

function MockInterview() {
  const {data, setData, loading, error} = useLoad<Interview | null>('/interviews/current');
  const action = useAction();
  const question = data?.question;
  const last = data?.turns.at(-1);
  return <>
    <Card title={question ? `Question ${(data?.turns.length || 0) + 1} of 5` : 'Adaptive mock interview'}>
      <Loading show={loading}/><Alert text={error || action.error}/>
      {!loading && !question && <>
        <p>{data?.score == null ? 'Practice five questions that adapt to your responses and draw on approved experiences when available.' : `Interview complete. Your score is ${data.score}%.`}</p>
        <button disabled={action.busy} onClick={() => void action.run(async () => {setData(await api('/interviews','POST'));})}>{action.busy ? 'Starting…' : data ? 'Start another interview' : 'Start interview'}</button>
      </>}
      {question && <><div className="tags"><Pill>{question.topic}</Pill><Pill>{question.difficulty}</Pill></div>
        <StructuredContent text={question.prompt} className="interview-prompt"/>
        <form key={question.id} onSubmit={event => {const payload = values(event); void action.run(async () => {
          const result = await api<Interview>(`/interviews/${data?.id}/answer`, 'POST', {...payload, question_id: question.id}); setData(result);
        });}}><InterviewAnswer key={question.id} busy={action.busy}/></form>
      </>}
    </Card>
    {question && last && <InterviewReview turn={last} number={data?.turns.length ?? 1}/>}
    {!question && data?.turns.map((turn, index) => <details className="card" key={turn.question.id}><summary>{turn.question.topic} · {turn.feedback.score}%</summary><InterviewReview turn={turn} number={index + 1}/></details>)}
  </>;
}

function RoadmapView() {
  const {data, setData, loading, error} = useLoad<Roadmap | null>('/roadmaps/current');
  const action = useAction();
  const [duration, setDuration] = useState(4);
  const [unit, setUnit] = useState<'weeks' | 'months'>('weeks');
  useEffect(() => {
    setDuration(data?.duration ?? 4);
    setUnit(data?.unit ?? 'weeks');
  }, [data?.duration, data?.unit]);
  return <>
    <Card title="Your learning roadmap"><Loading show={loading}/><p className="muted">{data ? `${data.tasks.filter(task => task.completed).length} of ${data.tasks.length} tasks completed · ${data.weeks ?? 4} weeks` : 'Generate a plan using your target requirements and available assessment evidence.'}</p>
      <form onSubmit={event => {event.preventDefault(); void action.run(async () => setData(await api('/roadmaps/current', 'POST', {duration, unit})));}}>
        <div className="columns"><label>Plan duration<input type="number" min={1} max={unit === 'months' ? 12 : 52} required disabled={loading || action.busy} value={duration} onChange={event => setDuration(Number(event.target.value))}/></label>
          <label>Duration unit<select value={unit} disabled={loading || action.busy} onChange={event => {const selected = event.target.value as 'weeks' | 'months'; setUnit(selected); setDuration(value => Math.min(value, selected === 'months' ? 12 : 52));}}><option value="weeks">Weeks</option><option value="months">Months</option></select></label></div>
        {unit === 'months' && <p className="muted">Month-based plans use 4 planning weeks per month. A 3-month plan covers 12 weeks.</p>}
        <Alert text={error || action.error}/><button disabled={loading || action.busy}>{action.busy ? 'Generating roadmap…' : data ? 'Update roadmap' : 'Generate roadmap'}</button>
      </form>
    </Card>
    {data && <div className="columns">{Array.from({length: data.weeks ?? 4}, (_, index) => index + 1).map(week => <Card key={week} title={'Week ' + week}>{data.tasks.filter(task => task.week === week).map(task =>
      <label className="task" key={task.id}><input type="checkbox" checked={task.completed} disabled={action.busy} onChange={event => {const completed = event.target.checked; void action.run(async () => setData(await api('/roadmaps/current/tasks/' + task.id, 'PATCH', {completed})));}}/>
      <span><strong>{task.topic}</strong><span>{task.activity}</span><span className="muted">{task.outcome}</span></span></label>)}</Card>)}</div>}
  </>;
}

function ReportView() {
  const {data, error, loading} = useLoad<Report>('/reports/latest');
  return <><Loading show={loading}/><Alert text={error}/>{data && <>
    <Card title="Placement readiness"><div className="score">{data.score == null ? 'Pending' : data.score + '%'}</div>
      <p>{data.coverage} of 5 components available. Scores summarize preparation evidence.</p>
      {data.components.map(item => <div key={item.kind} className="component">
        <strong className="capitalize">{item.kind.replace('_', ' ')}</strong><span>{item.weight}% weight</span><span>{item.score == null ? 'Pending' : item.score + '%'}</span>
        <progress aria-label={item.kind} max={100} value={item.score ?? 0}/></div>)}</Card>
    <Card title="Skills and evidence"><Gaps gaps={data.gaps}/></Card>
    {data.evidence.length > 0 && <Card title="Latest assessment evidence">{data.evidence.map((item, i) => <div key={i} className="list-row"><span>{item.explanation}</span><Pill>{item.score}%</Pill></div>)}</Card>}
  </>}</>;
}

function Profile({user, setUser}: {user: User; setUser: (user: User) => void}) {
  const action = useAction();
  const [saved, setSaved] = useState(false);
  return <Card title="Account details"><form onSubmit={event => {const fields = values(event); void action.run(async () => {setUser(await api('/profile','PATCH',fields)); setSaved(true);});}}>
    <label>Name<input name="name" defaultValue={user.name} required maxLength={100}/></label>
    <label>Username<input value={user.username || user.email} disabled/></label>
    <label>Program<input name="program" defaultValue={user.profile.program} maxLength={120}/></label>
    <label>Graduation year<input name="graduation" defaultValue={user.profile.graduation} maxLength={20}/></label>
    <Alert text={action.error}/><button disabled={action.busy}>Save profile</button>{saved && <p role="status">Profile saved.</p>}
  </form></Card>;
}

function ServerStartup({children}: {children: ReactNode}) {
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError('');
    void waitForServer(controller.signal).then(() => {
      if (!controller.signal.aborted) setReady(true);
    }).catch(failure => {
      if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'Could not connect to the server.');
    });
    return () => controller.abort();
  }, [retry]);
  if (ready) return <>{children}</>;
  return <main className="loading"><Logo/>
    {error ? <><Alert text={error}/><button onClick={() => {setError(''); setRetry(value => value + 1);}}>Try connecting again</button></>
      : <div role="status" aria-live="polite"><h1>Starting server…</h1><p>Please wait while we connect. The first visit after inactivity can take about a minute.</p></div>}
  </main>;
}

function App() {
  const current = useLoad<User>('/profile');
  const [user, setUser] = useState<User | null>();
  const [page, setPage] = useState<Page>('overview');
  const [menu, setMenu] = useState(false);
  const logout = useAction();
  useEffect(() => {if (!current.loading && user === undefined) setUser(current.data ?? null);}, [current.loading, current.data, user]);
  function navigate(next: Page) {setPage(next); setMenu(false); window.scrollTo(0, 0);}
  function accept(next: User) {setUser(next); navigate(next.role === 'student' ? 'overview' : 'experiences');}
  if (user === undefined) return <main className="loading"><Logo/><Loading show/></main>;
  if (!user) return <Auth onUser={accept}/>;
  const actual = user.role === 'student' || page === 'profile' ? page : 'experiences';
  const nav = user.role === 'student' ? navigation : navigation.filter(([key]) => key === 'experiences' || key === 'profile');
  const title = ['moderator', 'administrator'].includes(user.role) && actual === 'experiences' ? 'Experience review' : navigation.find(([key]) => key === actual)?.[1];
  const needsTarget = ['skills', 'coding', 'aptitude', 'communication', 'interview', 'roadmap', 'report'].includes(actual);
  const refresh = async () => setUser(await api<User>('/profile'));
  let body: ReactNode;
  if (needsTarget && !user.target?.id) body = <Card title="Add your target job"><p>Choose a company and role and add its job description to start this activity.</p><button onClick={() => navigate('target')}>Set up your target</button></Card>;
  else switch (actual) {
    case 'overview': body = <Dashboard user={user} navigate={navigate}/>; break;
    case 'target': body = <TargetSetup user={user} refresh={refresh} navigate={navigate}/>; break;
    case 'skills': body = <SkillGaps user={user}/>; break;
    case 'coding': case 'aptitude': case 'communication': body = <DynamicTests key={actual} kind={actual}/>; break;
    case 'interview': body = <MockInterview/>; break;
    case 'experiences': body = <Experiences user={user}/>; break;
    case 'roadmap': body = <RoadmapView/>; break;
    case 'report': body = <ReportView/>; break;
    case 'profile': body = <Profile user={user} setUser={setUser}/>; break;
  }
  return <div className="shell">
    <aside className={menu ? 'sidebar open' : 'sidebar'}><Logo compact/><div className="navigation"><p>Your workspace</p><nav aria-label="Workspace">{nav.map(([key, label, Icon]) => <button key={key} aria-current={actual === key ? 'page' : undefined} onClick={() => navigate(key)}><Icon size={19}/>{label}</button>)}</nav></div>
      <div className="sidebar-bottom"><div className="account"><span className="avatar">{user.name.slice(0, 1).toUpperCase()}</span><div><strong>{user.name}</strong><span className="capitalize">{user.role}</span></div></div>
      <button className="secondary" disabled={logout.busy} onClick={() => void logout.run(async () => {await api('/auth/logout','POST'); setUser(null);})}><LogOut size={17}/>Sign out</button><Alert text={logout.error}/></div>
    </aside>
    <div className="main"><header className="topbar"><button className="menu secondary" aria-label="Toggle navigation" aria-expanded={menu} onClick={() => setMenu(!menu)}><Menu size={21}/></button>
      <div className="breadcrumb">{['moderator', 'administrator'].includes(user.role) ? <ShieldCheck size={19}/> : <BriefcaseBusiness size={19}/>}<span>Workspace</span><span className="slash">/</span><strong>{title}</strong></div>
      {user.demo && <Pill><Check size={14}/> Demo mode</Pill>}</header>
      <main className="content">{user.demo && <p className="demo-note">Demo mode uses simulated AI feedback and labeled sample experiences.</p>}{actual !== 'overview' && <h1 className="page-title">{title}</h1>}{body}</main>
    </div>
  </div>;
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><ServerStartup><App/></ServerStartup></React.StrictMode>);
