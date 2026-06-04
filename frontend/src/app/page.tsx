'use client';

import { useState, useRef, useCallback } from 'react';

interface Paper {
  id: string;
  title: string;
  authors: { name: string }[];
  abstract: string;
  url: string;
  source: string;
  published_date?: string;
  citation_count?: number;
}

interface SearchResult {
  papers: Paper[];
  total_found: number;
  query: string;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const CAPABILITIES = [
  { value: 'paper_summary', label: 'Paper Summary' },
  { value: 'strategy_extraction', label: 'Strategy Extraction' },
  { value: 'backtest_idea', label: 'Backtest Checklist' },
  { value: 'literature_gap', label: 'Literature Gaps' },
];

const RESULTS_PER_PAGE = 10;

function PaperSkeleton() {
  return (
    <div
      style={{
        padding: 16,
        marginBottom: 12,
        border: '1px solid #eee',
        borderRadius: 8,
        backgroundColor: '#fafafa',
      }}
    >
      <div
        style={{
          height: 20,
          width: '80%',
          backgroundColor: '#e0e0e0',
          borderRadius: 4,
          marginBottom: 8,
          animation: 'pulse 1.5s ease-in-out infinite',
        }}
      />
      <div
        style={{
          height: 14,
          width: '40%',
          backgroundColor: '#e8e8e8',
          borderRadius: 4,
          marginBottom: 4,
          animation: 'pulse 1.5s ease-in-out 0.2s infinite',
        }}
      />
      <div
        style={{
          height: 12,
          width: '25%',
          backgroundColor: '#f0f0f0',
          borderRadius: 4,
          animation: 'pulse 1.5s ease-in-out 0.4s infinite',
        }}
      />
    </div>
  );
}

function Spinner() {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#666' }}>
      <div
        style={{
          width: 18,
          height: 18,
          border: '3px solid #e0e0e0',
          borderTop: '3px solid #0070f3',
          borderRadius: '50%',
          animation: 'spin 0.8s linear infinite',
        }}
      />
      <span>Generating AI summary...</span>
    </div>
  );
}

export default function Home() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<SearchResult | null>(null);
  const [error, setError] = useState('');
  const [queryError, setQueryError] = useState('');
  const [selectedPaper, setSelectedPaper] = useState<Paper | null>(null);
  const [summary, setSummary] = useState('');
  const [summarizing, setSummarizing] = useState(false);
  const [summaryError, setSummaryError] = useState('');
  const [hoveredPaperId, setHoveredPaperId] = useState<string | null>(null);
  const [visibleCount, setVisibleCount] = useState(RESULTS_PER_PAGE);
  const [summaryCapability, setSummaryCapability] = useState('paper_summary');
  const [summaryPaperId, setSummaryPaperId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const requestInFlight = useRef(false);
  const summarizeInFlight = useRef(false);

  const fetchWithTimeout = useCallback(async (url: string, options: RequestInit, timeoutMs = 30000) => {
    const controller = new AbortController();
    abortRef.current = controller;
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const res = await fetch(url, { ...options, signal: controller.signal });

      const contentType = res.headers.get('content-type');
      if (!contentType || !contentType.includes('application/json')) {
        const text = await res.text();
        throw new Error(`Server returned non-JSON: ${text.substring(0, 200)}`);
      }

      if (res.status === 429) {
        throw new Error('RATE_LIMIT');
      }

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || data.message || `Request failed with status ${res.status}`);
      }

      return await res.json();
    } finally {
      clearTimeout(timeoutId);
      abortRef.current = null;
    }
  }, []);

  const performSearch = useCallback(async (searchQuery: string) => {
    if (requestInFlight.current) return;
    requestInFlight.current = true;

    setLoading(true);
    setError('');
    setResults(null);
    setSelectedPaper(null);
    setSummary('');
    setSummaryError('');
    setSummaryPaperId(null);
    setVisibleCount(RESULTS_PER_PAGE);

    try {
      const data: SearchResult = await fetchWithTimeout(
        `${API_URL}/search`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            query: searchQuery,
            max_results: 30,
            sources: ['arxiv', 'semantic_scholar'],
          }),
        },
        30000
      );
      setResults(data);
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        setError('Search timed out. Please try again.');
      } else if (err instanceof Error && err.message === 'RATE_LIMIT') {
        setError('Too many requests. Please wait a moment and try again.');
      } else {
        setError(err instanceof Error ? err.message : 'Failed to search. Make sure the QuantDig API is running.');
      }
    } finally {
      setLoading(false);
      requestInFlight.current = false;
    }
  }, [fetchWithTimeout]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      setQueryError('Please enter a search query.');
      return;
    }
    setQueryError('');
    await performSearch(trimmed);
  };

  const handleSummarize = async (paper: Paper, capability?: string) => {
    const cap = capability || summaryCapability;

    if (summarizeInFlight.current && summaryPaperId === paper.id) return;
    summarizeInFlight.current = true;

    setSelectedPaper(paper);
    setSummaryPaperId(paper.id);
    setSummarizing(true);
    setSummary('');
    setSummaryError('');

    try {
      const data = await fetchWithTimeout(
        `${API_URL}/summarize`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ paper_id: paper.id, capability: cap }),
        },
        60000
      );
      setSummary(data.content);
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        setSummaryError('Summarization timed out. Please try again.');
      } else if (err instanceof Error && err.message === 'RATE_LIMIT') {
        setSummaryError('Rate limit exceeded. Please wait a moment and try again.');
      } else {
        setSummaryError(
          err instanceof Error ? err.message : 'Failed to generate summary. Check your API key configuration.'
        );
      }
    } finally {
      setSummarizing(false);
      summarizeInFlight.current = false;
    }
  };

  const handleLoadMore = () => {
    setVisibleCount((prev) => prev + RESULTS_PER_PAGE);
  };

  const visiblePapers = results ? results.papers.slice(0, visibleCount) : [];
  const hasMore = results ? results.papers.length > visibleCount : false;

  return (
    <>
      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
        .search-form {
          display: flex;
          gap: 10px;
          margin-bottom: 30px;
          flex-wrap: wrap;
        }
        .search-input {
          flex: 1 1 200px;
          min-width: 0;
          padding: 12px 16px;
          font-size: 1rem;
          border: 2px solid #ddd;
          border-radius: 8px;
          outline: none;
          transition: border-color 0.2s;
        }
        .search-input:focus {
          border-color: #0070f3;
        }
        .search-input.error {
          border-color: #c00;
        }
        .search-btn {
          padding: 12px 24px;
          font-size: 1rem;
          background-color: #0070f3;
          color: white;
          border: none;
          border-radius: 8px;
          cursor: pointer;
          white-space: nowrap;
        }
        .search-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
        .retry-btn {
          padding: 8px 16px;
          font-size: 0.9rem;
          background-color: #0070f3;
          color: white;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          margin-top: 8px;
        }
        .paper-card {
          padding: 16px;
          margin-bottom: 12px;
          border: 1px solid #eee;
          border-radius: 8px;
          cursor: pointer;
          transition: background 0.2s, box-shadow 0.2s;
          background: white;
        }
        .paper-card:hover {
          box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }
        .paper-card.selected {
          background: #f0f7ff;
        }
        .capability-select {
          padding: 6px 10px;
          font-size: 0.85rem;
          border: 1px solid #ddd;
          border-radius: 6px;
          background: white;
          cursor: pointer;
        }
        .load-more-btn {
          display: block;
          margin: 16px auto 0;
          padding: 10px 32px;
          font-size: 0.95rem;
          background: #f5f5f5;
          color: #333;
          border: 1px solid #ddd;
          border-radius: 8px;
          cursor: pointer;
          transition: background 0.2s;
        }
        .load-more-btn:hover {
          background: #ebebeb;
        }
        .footer-link {
          color: #0070f3;
          text-decoration: none;
        }
        .footer-link:hover {
          text-decoration: underline;
        }
        @media (max-width: 600px) {
          h1 { font-size: 1.8rem !important; }
          .search-form { flex-direction: column; }
          .search-btn { width: 100%; }
          .paper-card h3 { font-size: 0.95rem !important; }
        }
      `}</style>

      <div style={{ maxWidth: 900, margin: '0 auto', padding: '20px', fontFamily: 'system-ui, sans-serif' }}>
        <header style={{ textAlign: 'center', marginBottom: 40 }}>
          <h1 style={{ fontSize: '2.5rem', margin: 0 }}>
            QuantDig <span style={{ fontSize: '2rem' }}>{'🔍📈'}</span>
          </h1>
          <p style={{ color: '#666', fontSize: '1.1rem' }}>
            AI Research Assistant for Quantitative Trading & Finance
          </p>
        </header>

        <form onSubmit={handleSearch} className="search-form">
          <input
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              if (queryError) setQueryError('');
            }}
            placeholder="Search quant finance papers... (e.g., 'pairs trading machine learning 2024')"
            className={`search-input${queryError ? ' error' : ''}`}
          />
          <button type="submit" disabled={loading} className="search-btn">
            {loading ? 'Searching...' : 'Search'}
          </button>
        </form>

        {queryError && (
          <div
            style={{
              padding: 12,
              backgroundColor: '#fff8e1',
              borderRadius: 8,
              marginBottom: 16,
              color: '#8d6e00',
              fontSize: '0.9rem',
            }}
          >
            {'⚠ '}{queryError}
          </div>
        )}

        {error && (
          <div
            style={{
              padding: 16,
              backgroundColor: '#fff0f0',
              borderRadius: 8,
              marginBottom: 20,
              color: '#c00',
            }}
          >
            <div style={{ marginBottom: error.includes('retry') || error.includes('Try again') || error.includes('try again') ? 8 : 0 }}>
              {error}
            </div>
            <button className="retry-btn" onClick={() => performSearch(query.trim())}>
              Retry
            </button>
          </div>
        )}

        {loading && (
          <div style={{ marginBottom: 30 }}>
            <h2 style={{ fontSize: '1.3rem', marginBottom: 16, color: '#666' }}>Searching...</h2>
            {[1, 2, 3].map((i) => (
              <PaperSkeleton key={i} />
            ))}
          </div>
        )}

        {results && !loading && (
          <div style={{ marginBottom: 30 }}>
            <h2 style={{ fontSize: '1.3rem', marginBottom: 16 }}>
              Found {results.total_found} papers for &ldquo;{results.query}&rdquo;
            </h2>

            {results.papers.length === 0 ? (
              <div
                style={{
                  textAlign: 'center',
                  padding: 40,
                  color: '#999',
                  border: '1px dashed #ddd',
                  borderRadius: 8,
                }}
              >
                <div style={{ fontSize: '2rem', marginBottom: 8 }}>{'📭'}</div>
                <p style={{ fontSize: '1rem', margin: 0 }}>No papers found. Try a different query.</p>
              </div>
            ) : (
              <>
                {visiblePapers.map((paper, idx) => (
                  <div
                    key={paper.id}
                    onClick={() => handleSummarize(paper)}
                    onMouseEnter={() => setHoveredPaperId(paper.id)}
                    onMouseLeave={() => setHoveredPaperId(null)}
                    className={`paper-card${selectedPaper?.id === paper.id ? ' selected' : ''}`}
                    style={{
                      backgroundColor:
                        hoveredPaperId === paper.id && selectedPaper?.id !== paper.id
                          ? '#f8f8f8'
                          : undefined,
                    }}
                  >
                    <h3 style={{ margin: '0 0 4px', fontSize: '1.05rem' }}>
                      {idx + 1}. {paper.title}
                    </h3>
                    <p style={{ margin: '0 0 4px', fontSize: '0.85rem', color: '#666' }}>
                      {paper.authors.slice(0, 3).map((a) => a.name).join(', ')}
                      {paper.authors.length > 3 ? ' et al.' : ''}
                    </p>
                    <p style={{ margin: '0 0 4px', fontSize: '0.8rem', color: '#999' }}>
                      {paper.source}
                      {paper.published_date
                        ? ` • ${new Date(paper.published_date).toLocaleDateString()}`
                        : ''}
                      {paper.citation_count != null ? ` • ${paper.citation_count} citations` : ''}
                    </p>
                  </div>
                ))}

                {hasMore && (
                  <button onClick={handleLoadMore} className="load-more-btn">
                    Load more ({results.papers.length - visibleCount} remaining)
                  </button>
                )}
              </>
            )}
          </div>
        )}

        {selectedPaper && (
          <div
            style={{
              padding: 20,
              backgroundColor: '#f9f9f9',
              borderRadius: 8,
              border: '1px solid #e0e0e0',
            }}
          >
            <h2 style={{ fontSize: '1.2rem', margin: '0 0 8px' }}>{selectedPaper.title}</h2>
            <p style={{ fontSize: '0.85rem', color: '#666', margin: '0 0 12px' }}>
              <a
                href={selectedPaper.url}
                target="_blank"
                rel="noopener noreferrer"
                style={{ color: '#0070f3' }}
              >
                View on {selectedPaper.source === 'arxiv' ? 'ArXiv' : 'Semantic Scholar'}
              </a>
            </p>

            <div
              style={{
                display: 'flex',
                gap: 8,
                marginBottom: 16,
                alignItems: 'center',
                flexWrap: 'wrap',
              }}
            >
              <select
                value={summaryCapability}
                onChange={(e) => setSummaryCapability(e.target.value)}
                className="capability-select"
              >
                {CAPABILITIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
              <button
                className="retry-btn"
                onClick={() => handleSummarize(selectedPaper)}
                disabled={summarizing}
                style={{ marginTop: 0 }}
              >
                {summarizing && summaryPaperId === selectedPaper.id ? 'Generating...' : 'Generate'}
              </button>
            </div>

            {summarizing && summaryPaperId === selectedPaper.id ? (
              <Spinner />
            ) : summaryError && summaryPaperId === selectedPaper.id ? (
              <div style={{ padding: 12, backgroundColor: '#fff0f0', borderRadius: 6, color: '#c00' }}>
                <div style={{ marginBottom: 8 }}>{summaryError}</div>
                <button
                  className="retry-btn"
                  onClick={() => handleSummarize(selectedPaper)}
                  style={{ marginTop: 0 }}
                >
                  Retry
                </button>
              </div>
            ) : summary && summaryPaperId === selectedPaper.id ? (
              <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>{summary}</div>
            ) : (
              <p style={{ color: '#999', fontSize: '0.9rem' }}>
                Select a capability and click Generate to create an AI summary.
              </p>
            )}
          </div>
        )}

        <footer style={{ marginTop: 60, textAlign: 'center', color: '#999', fontSize: '0.85rem' }}>
          <p>
            Powered by your own LLM API key &bull;{' '}
            <a
              href="https://github.com/quantdig"
              className="footer-link"
              rel="noopener noreferrer"
            >
              GitHub
            </a>
          </p>
        </footer>
      </div>
    </>
  );
}