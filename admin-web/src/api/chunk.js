import http from "./http"

export const getChunkTree = (docId) => http.get(`/documents/${docId}/chunks/tree`)
export const listChunks = (docId, params) => http.get(`/documents/${docId}/chunks`, { params })
export const getChunk = (chunkId) => http.get(`/chunks/${chunkId}`)
export const updateChunk = (chunkId, data) => http.put(`/chunks/${chunkId}`, data)
