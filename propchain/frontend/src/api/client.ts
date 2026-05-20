import axios from "axios";

/** Upload + OCR can exceed 60s when Tesseract runs (scanned PDFs). */
export const api = axios.create({
  baseURL: "/",
  timeout: 180000
});

