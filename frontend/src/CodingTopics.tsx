import {useEffect, useState} from 'react';
import {api} from './api';

type SyllabusSection = {section: string; topics: string[]};

export function CodingTopics() {
  const [sections, setSections] = useState<SyllabusSection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    api<SyllabusSection[]>('/coding/syllabus')
      .then(data => {if (active) setSections(data);})
      .catch(() => {if (active) setError('The coding syllabus could not be loaded. Please reload the page.');})
      .finally(() => {if (active) setLoading(false);});
    return () => {active = false;};
  }, []);
  return <details className="aptitude-syllabus"><summary>View coding syllabus</summary>
    <p className="muted">DSA coding-round syllabus. When no relevant approved senior coding question is available, questions are generated from these topics. Difficulty adapts after each evaluated answer.</p>
    {loading && <p role="status">Loading coding syllabus…</p>}
    {error && <p role="status">{error}</p>}
    <div className="syllabus-sections">{sections.map((section, index) => <section key={section.section}>
      <h3>Section {index + 1} · {section.section}</h3>
      <ul>{section.topics.map((topic, topicIndex) => <li key={`${topicIndex}-${topic}`}>{topic}</li>)}</ul>
    </section>)}</div>
  </details>;
}
