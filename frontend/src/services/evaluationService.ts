import api from './api'
import type { Overview, ReportName } from '../types/evaluation'
export async function getEvaluationOverview(signal?: AbortSignal) {
  const {data} = await api.get<Overview>('/api/evaluation/overview', {signal})
  return data
}
export async function getEvaluationCases<T>(name: ReportName, signal?: AbortSignal) {
  const {data} = await api.get<{report:{case_results:T[]}}>(`/api/evaluation/reports/${name}`, {signal})
  return data.report.case_results
}
