import http from "./http"

export const listDocuments = (kbId, params) => http.get(`/kb/${kbId}/documents`, { params })
export const uploadDocument = (kbId, formData) =>
  http.post(`/kb/${kbId}/documents`, formData, { headers: { "Content-Type": "multipart/form-data" } })
export const getDocument = (docId) => http.get(`/documents/${docId}`)
export const previewDocument = (docId) => http.get(`/documents/${docId}/preview`)
export const reparseDocument = (docId) => http.post(`/documents/${docId}/reparse`)
export const deleteDocument = (docId) => http.delete(`/documents/${docId}`)
