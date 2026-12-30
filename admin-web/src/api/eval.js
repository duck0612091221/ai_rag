import http from "./http"

export const listDatasets = () => http.get("/eval/datasets")
export const createDataset = (data) => http.post("/eval/datasets", data)
export const listSamples = (dsId, params) => http.get(`/eval/datasets/${dsId}/samples`, { params })
export const listRuns = (params) => http.get("/eval/runs", { params })
export const createRun = (data) => http.post("/eval/runs", data)
export const getRun = (runId) => http.get(`/eval/runs/${runId}`)
export const compareRuns = (runIds) => http.get("/eval/runs:compare", { params: { run_ids: runIds.join(",") } })
