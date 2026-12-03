import {useEffect, useState} from 'react';
import {api} from './api';

export function AptitudeTopics() {
  const [sections, setSections] = useState<{section: string; topics: string[]; scopes?: Record<string, string>}[]>([]);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    api<{section: string; topics: string[]; scopes?: Record<string, string>}[]>('/aptitude/syllabus').then(data => {if (active) setSections(data);})
      .catch(() => {if (active) setError('The topic list could not be loaded. Please reload the page.');});
    return () => {active = false;};
  }, []);
  return <details className="aptitude-syllabus"><summary>View aptitude syllabus</summary>
    <p className="muted">Tests use only these topics. Concepts can repeat with different wording, values, passages, and examples. Target-role mode changes the context, not the syllabus.</p>
    {error && <p role="status">{error}</p>}
    <div className="syllabus-sections">{sections.map((section, index) => <section key={section.section}><h3>Section {index + 1} · {section.section}</h3><ul>{section.topics.map(topic => <li key={topic}><strong>{topic}</strong>{section.scopes?.[topic] && <div>{section.scopes[topic]}</div>}</li>)}</ul></section>)}</div>
  </details>;
}
