import http from "./http"

export const listKb = (params) => http.get("/kb", { params })
export const createKb = (data) => http.post("/kb", data)
export const getKb = (kbId) => http.get(`/kb/${kbId}`)
export const updateKb = (kbId, data) => http.put(`/kb/${kbId}`, data)
export const deleteKb = (kbId) => http.delete(`/kb/${kbId}`)
