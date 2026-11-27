import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import {
  RefreshCw,
  Target,
  ShieldCheck,
  Timer,
  ListChecks,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import {
  getEvaluationOverview,
  getEvaluationCases,
} from "../services/evaluationService";
import type {
  Overview,
  AnswerCase,
  OptimizationCase,
} from "../types/evaluation";
const pct = (n?: number | null) =>
  typeof n === "number" && Number.isFinite(n)
    ? `${(n * 100).toFixed(2)}%`
    : "N/A";
const seconds = (n?: number | null) =>
  typeof n === "number" && Number.isFinite(n)
    ? `${(n / 1000).toFixed(2)} s`
    : "N/A";
const percent = (n: number) => n * 100;
const label = (s: string) => s.replaceAll("_", " ");
const panel = "rounded-xl border border-line bg-white p-5 shadow-sm";
const control =
  "rounded-lg border border-line bg-white px-3 py-2 text-sm text-heading";
function Section({
  title,
  description,
  children,
}: {
  title: string;
  description?: string;
  children: ReactNode;
}) {
  return (
    <section className={panel}>
      <h2 className="text-lg font-semibold text-heading">{title}</h2>
      {description && <p className="mt-1 text-xs text-muted">{description}</p>}
      <div className="mt-5">{children}</div>
    </section>
  );
}
function Bars({
  data,
  keys,
  max = 100,
}: {
  data: Record<string, string | number>[];
  keys: string[];
  max?: number;
}) {
  return (
    <div className="h-72 min-w-0">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ bottom: 15 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} />
          <YAxis domain={[0, max]} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Legend />
          {keys.map((key, i) => (
            <Bar
              key={key}
              dataKey={key}
              fill={["#2563eb", "#94a3b8", "#059669", "#d97706"][i % 4]}
              radius={[4, 4, 0, 0]}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
export default function EvaluationPage() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [loading, setLoading] = useState(true),
    [error, setError] = useState(""),
    [refresh, setRefresh] = useState(0);
  const [k, setK] = useState("5"),
    [queryType, setQueryType] = useState("original");
  const [detail, setDetail] = useState<"answer" | "optimized_retrieval" | "">(
    "",
  );
  const [answers, setAnswers] = useState<AnswerCase[]>([]),
    [optimization, setOptimization] = useState<OptimizationCase[]>([]);
  const [detailLoading, setDetailLoading] = useState(false),
    [detailError, setDetailError] = useState("");
  const [search, setSearch] = useState(""),
    [filter, setFilter] = useState("all"),
    [expanded, setExpanded] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    getEvaluationOverview(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setOverview(data);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setError(
            "Unable to load evaluation reports. Check the backend and refresh.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [refresh]);

  useEffect(() => {
    if (!detail) return;

    const controller = new AbortController();

    const task =
      detail === "answer"
        ? getEvaluationCases<AnswerCase>(detail, controller.signal).then(
            (data) => {
              if (!controller.signal.aborted) {
                setAnswers(data);
              }
            },
          )
        : getEvaluationCases<OptimizationCase>(detail, controller.signal).then(
            (data) => {
              if (!controller.signal.aborted) {
                setOptimization(data);
              }
            },
          );

    task
      .catch(() => {
        if (!controller.signal.aborted) {
          setDetailError("Unable to load case details. Refresh to retry.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setDetailLoading(false);
        }
      });

    return () => controller.abort();
  }, [detail, refresh]);

  function resetDetailState() {
    setDetailLoading(true);
    setDetailError("");
    setAnswers([]);
    setOptimization([]);
    setExpanded("");
  }

  function handleRefresh() {
    setLoading(true);
    setError("");
    setOverview(null);

    if (detail) {
      resetDetailState();
    }

    setRefresh((previous) => previous + 1);
  }

  function handleDetailChange(nextDetail: "answer" | "optimized_retrieval") {
    if (detail === nextDetail) return;

    resetDetailState();
    setDetail(nextDetail);
  }

  const r = overview?.reports,
    a = r?.answer?.summary,
    o = r?.optimized_retrieval,
    strategies = r?.retrieval,
    pools = r?.candidate_pool?.summary ?? [];
  const metrics = [
    {
      title: "Retrieval recall",
      value: pct(o?.summary.optimized.mean_recall),
      description: "Optimized retrieval · labelled pages",
      icon: Target,
    },
    {
      title: "Grounding score",
      value: pct(a?.mean_grounding_score),
      description: "Mean automated claim verification",
      icon: ShieldCheck,
    },
    {
      title: "Response latency",
      value: seconds(a?.average_success_latency_ms),
      description: "Mean successful answer request",
      icon: Timer,
    },
    {
      title: "Literal fact coverage",
      value: pct(a?.mean_literal_fact_coverage),
      description: "Expected phrase matching",
      icon: ListChecks,
    },
  ];
  const strategyData = Object.entries(strategies?.summary ?? {}).flatMap(
    ([name, s]) => {
      const m = s.metrics[k];
      return m
        ? [
            {
              name: label(name),
              Recall: percent(m.mean_recall),
              "Hit rate": percent(m.hit_rate),
              Precision: percent(m.mean_precision),
              MRR: percent(m.mrr ?? 0),
            },
          ]
        : [];
    },
  );
  const poolData = Array.from(new Set(pools.map((p) => p.pool_size)))
    .sort((a, b) => a - b)
    .map((size) => ({
      name: String(size),
      ...Object.fromEntries(
        pools
          .filter((p) => p.pool_size === size && p.query_type === queryType)
          .map((p) => [p.strategy, percent(p.mean_recall)]),
      ),
    }));
  const visible = answers.filter(
    (c) =>
      (filter === "all" || c.status === filter) &&
      `${c.case_id} ${c.question} ${c.category}`
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-[11px] font-semibold tracking-widest text-primary">
            PERFORMANCE ANALYTICS
          </p>
          <h1 className="mt-2 text-3xl font-semibold text-heading">
            System evaluation
          </h1>
          <p className="mt-2 text-sm text-muted">
            Saved development benchmark results · not live telemetry
          </p>
        </div>
        <button
          className={control}
          disabled={loading}
          onClick={handleRefresh}
        >
          <RefreshCw
            className={`mr-2 inline ${loading ? "animate-spin" : ""}`}
            size={16}
          />
          Refresh reports
        </button>
      </header>
      {loading ? (
        <p role="status" className={panel}>
          Loading evaluation reports…
        </p>
      ) : error ? (
        <p role="alert" className={panel}>
          {error}
        </p>
      ) : (
        overview && (
          <>
            <p className="text-sm text-muted">
              {overview.available_reports}/{overview.total_reports} reports
              available
            </p>
            {Object.entries(overview.errors).map(([name, msg]) => (
              <p
                key={name}
                role="alert"
                className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800"
              >
                {label(name)}: {msg}
              </p>
            ))}
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {metrics.map((m) => (
                <div key={m.title} className={panel}>
                  <m.icon className="mb-4 text-primary" size={23} />
                  <p className="text-sm text-muted">{m.title}</p>
                  <p className="mt-2 text-3xl font-semibold text-heading">
                    {m.value}
                  </p>
                  <p className="mt-2 text-xs text-muted">{m.description}</p>
                </div>
              ))}
            </div>
            {strategies && (
              <Section
                title="Retrieval strategy comparison"
                description={`Unique labelled document pages · ${strategies.evaluated_cases} answerable cases · metrics scaled to 0–100`}
              >
                <label className="text-sm">
                  Top K{" "}
                  <select
                    className={control}
                    value={k}
                    onChange={(e) => setK(e.target.value)}
                  >
                    {strategies.configuration.top_k_values.map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                </label>
                <Bars
                  data={strategyData}
                  keys={["Recall", "Hit rate", "Precision", "MRR"]}
                />
                <div className="flex flex-wrap gap-4 text-xs text-muted">
                  {Object.entries(strategies.summary).map(([n, s]) => (
                    <span key={n}>
                      {label(n)}: {s.average_latency_ms} ms
                    </span>
                  ))}
                </div>
              </Section>
            )}
            {o && (
              <Section
                title="Retrieval optimization"
                description="Paired baseline and optimized experiment"
              >
                <Bars
                  data={(
                    [
                      "mean_recall",
                      "hit_rate",
                      "mean_precision",
                      "mean_document_coverage",
                    ] as const
                  ).map((key) => ({
                    name: label(key),
                    Baseline: percent(o.summary.baseline[key]!),
                    Optimized: percent(o.summary.optimized[key]!),
                  }))}
                  keys={["Baseline", "Optimized"]}
                />
                <p className="text-sm text-body">
                  Recall change:{" "}
                  {(o.improvements.mean_recall_change * 100).toFixed(2)}{" "}
                  percentage points · {o.improvements.improved_cases} improved,{" "}
                  {o.improvements.unchanged_cases} unchanged,{" "}
                  {o.improvements.degraded_cases} degraded.
                </p>
                <p className="mt-2 text-sm text-muted">
                  Latency: {seconds(o.summary.baseline.average_latency_ms)} →{" "}
                  {seconds(o.summary.optimized.average_latency_ms)} · Mean
                  context tokens: {o.summary.baseline.average_context_tokens} →{" "}
                  {o.summary.optimized.average_context_tokens}
                </p>
                <div className="mt-4 flex flex-wrap gap-2">
                  {Object.entries(o.targets).map(([n, pass]) => (
                    <span
                      key={n}
                      className={`rounded-md px-3 py-2 text-xs ${pass ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-800"}`}
                    >
                      {label(n)}: {pass ? "Met" : "Not met"}
                    </span>
                  ))}
                </div>
              </Section>
            )}
            {pools.length > 0 && (
              <Section
                title="Candidate pool analysis"
                description={`${r?.candidate_pool?.total_experiments} experiments · candidate recall (%) before final selection`}
              >
                <label className="text-sm">
                  Query type{" "}
                  <select
                    className={control}
                    value={queryType}
                    onChange={(e) => setQueryType(e.target.value)}
                  >
                    <option value="original">Original</option>
                    <option value="normalized">Normalized</option>
                  </select>
                </label>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={poolData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" />
                      <YAxis domain={[0, 100]} />
                      <Tooltip />
                      <Legend />
                      <Line dataKey="hybrid" stroke="#2563eb" strokeWidth={2} />
                      <Line dataKey="bm25" stroke="#059669" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Section>
            )}
            {r?.production_retrieval && (
              <Section
                title="Earlier pipeline stage analysis"
                description="Historical baseline; stages may apply to different subsets of cases."
              >
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr>
                        {[
                          "Stage",
                          "Cases",
                          "Recall",
                          "Hit rate",
                          "Latency",
                        ].map((x) => (
                          <th className="p-2" key={x}>
                            {x}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(r.production_retrieval.summary).map(
                        ([n, m]) => (
                          <tr key={n} className="border-t border-line">
                            <td className="p-2">{label(n)}</td>
                            <td>{m.evaluated_cases}</td>
                            <td>{pct(m.mean_recall)}</td>
                            <td>{pct(m.hit_rate)}</td>
                            <td>{seconds(m.average_latency_ms)}</td>
                          </tr>
                        ),
                      )}
                    </tbody>
                  </table>
                </div>
              </Section>
            )}
            {a && (
              <Section
                title="Answer evaluation"
                description="Historical benchmark; successful means request completed, not necessarily correct."
              >
                <p className="text-2xl font-semibold">
                  {a.successful_cases}/{a.total_cases} successful
                </p>
                <div className="my-4 flex h-3 overflow-hidden rounded-full bg-slate-200">
                  {[
                    [a.successful_cases, "bg-emerald-500"],
                    [a.failed_cases, "bg-red-500"],
                    [a.pending_cases, "bg-slate-400"],
                  ].map(([n, c], i) => (
                    <div
                      key={i}
                      className={String(c)}
                      style={{ width: `${(Number(n) / a.total_cases) * 100}%` }}
                    />
                  ))}
                </div>
                <p className="text-sm text-muted">
                  {a.failed_cases} failed · {a.pending_cases} pending ·{" "}
                  {a.answerable_successful_cases} successful answerable cases
                </p>
                <div className="mt-4 grid gap-3 sm:grid-cols-3">
                  {[
                    ["Direct citation coverage", pct(a.mean_citation_coverage)],
                    [
                      "Abstention success",
                      `${pct(a.abstention_success_rate)} (${a.abstention_successful_cases} successful abstention requests)`,
                    ],
                    ["Manual accuracy", pct(a.manual_accuracy)],
                  ].map(([n, v]) => (
                    <div className="rounded-lg bg-background p-3" key={n}>
                      <p className="text-xs text-muted">{n}</p>
                      <p className="mt-1 font-semibold">{v}</p>
                    </div>
                  ))}
                </div>
              </Section>
            )}
            <Section
              title="Test case explorer"
              description="Load saved case details on demand."
            >
              <div className="flex flex-wrap gap-2">
                <button
                  disabled={!a}
                  className={control}
                  onClick={() => handleDetailChange('answer')}
                >
                  Answer cases
                </button>
                <button
                  disabled={!o}
                  className={control}
                  onClick={() => handleDetailChange('optimized_retrieval')}
                >
                  Optimization cases
                </button>
              </div>
              {detailLoading ? (
                <p className="mt-4">Loading cases…</p>
              ) : detailError ? (
                <p role="alert" className="mt-4 text-red-700">
                  {detailError}
                </p>
              ) : detail === "answer" ? (
                <>
                  <div className="mt-4 flex flex-wrap gap-2">
                    <input
                      className={control}
                      aria-label="Search cases"
                      placeholder="Search case or question"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                    <select
                      className={control}
                      aria-label="Filter status"
                      value={filter}
                      onChange={(e) => setFilter(e.target.value)}
                    >
                      <option value="all">All recorded cases</option>
                      <option value="success">Successful</option>
                      <option value="error">Error</option>
                      <option value="failed">Failed</option>
                    </select>
                  </div>
                  <div className="mt-4">
                    {answers.length > 0 && (
                      <Bars
                        data={answers
                          .filter((c) => c.status === "success")
                          .map((c) => ({
                            name: c.case_id.replace("EVAL_", ""),
                            "Latency (s)": (c.latency_ms ?? 0) / 1000,
                          }))}
                        keys={["Latency (s)"]}
                        max={
                          Math.max(
                            1,
                            ...answers.map((c) => (c.latency_ms ?? 0) / 1000),
                          ) * 1.1
                        }
                      />
                    )}
                  </div>
                  {visible.length === 0 && (
                    <p className="mt-4 text-sm text-muted">
                      No matching recorded cases.
                    </p>
                  )}
                  {visible.map((c) => (
                    <article
                      key={c.case_id}
                      className="mt-3 rounded-lg border border-line p-4"
                    >
                      <button
                        className="w-full text-left"
                        aria-expanded={expanded === c.case_id}
                        onClick={() =>
                          setExpanded((v) => (v === c.case_id ? "" : c.case_id))
                        }
                      >
                        <p className="text-xs text-muted">
                          {c.case_id} · {c.status} · {seconds(c.latency_ms)}
                        </p>
                        <p className="mt-1 font-medium">{c.question}</p>
                        <p className="mt-2 text-xs text-muted">
                          Grounding {pct(c.grounding_score)} · Facts{" "}
                          {pct(c.expected_fact_coverage)} · Citations{" "}
                          {pct(c.citation_coverage)}
                        </p>
                      </button>
                      {expanded === c.case_id && (
                        <div className="mt-3 space-y-3 border-t border-line pt-3 text-sm">
                          <p>
                            Expected facts:{" "}
                            {c.expected_facts.join(", ") || "None"}
                          </p>
                          <p>
                            Expected abstention:{" "}
                            {c.should_abstain ? "Yes" : "No"} · Actual:{" "}
                            {c.abstained === undefined
                              ? "N/A"
                              : c.abstained
                                ? "Yes"
                                : "No"}
                          </p>
                          <p>Manual review: {c.manual_correctness}</p>
                          <pre className="whitespace-pre-wrap break-words rounded-lg bg-background p-3 font-sans">
                            {c.answer ?? c.error ?? "No answer recorded"}
                          </pre>
                          {c.response?.sources?.map((s) => (
                            <p key={s.source_id} className="text-xs text-muted">
                              Source {s.source_id}: {s.filename}, page{" "}
                              {s.page_number}
                            </p>
                          ))}
                        </div>
                      )}
                    </article>
                  ))}
                  <p className="mt-3 text-xs text-muted">
                    {a?.pending_cases ?? 0} pending cases are not recorded in
                    the report.
                  </p>
                </>
              ) : detail === "optimized_retrieval" ? (
                <div className="mt-4 space-y-2">
                  {optimization.map((c) => (
                    <div
                      key={c.case_id}
                      className="rounded-lg border border-line p-3 text-sm"
                    >
                      <p className="font-medium">
                        {c.case_id} · {c.question}
                      </p>
                      <p className="mt-2 text-muted">
                        Recall {pct(c.baseline.recall)} →{" "}
                        {pct(c.optimized.recall)} · Latency{" "}
                        {seconds(c.baseline.latency_ms)} →{" "}
                        {seconds(c.optimized.latency_ms)}
                      </p>
                    </div>
                  ))}
                </div>
              ) : null}
            </Section>
            <Section title="Evaluation limitations">
              <p className="text-sm leading-relaxed text-muted">
                Small development dataset, not an independent test set. Expected
                page labels may be incomplete. Literal fact coverage is not
                semantic accuracy. Grounding is an automated NLI signal and may
                miss valid evidence. The answer benchmark is partial and manual
                accuracy is unavailable. Historical results may not reflect
                current documents or deployment performance.
              </p>
            </Section>
          </>
        )
      )}
    </div>
  );
}
