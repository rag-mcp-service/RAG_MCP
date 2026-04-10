import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  timeout: 300000,
});

export async function uploadFramework(projectName, description, files) {
  const formData = new FormData();
  formData.append("project_name", projectName);
  formData.append("description", description);
  files.forEach((file) => formData.append("files", file));

  const response = await api.post("/ingest/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function ingestFromPath(projectName, directoryPath, description) {
  const formData = new FormData();
  formData.append("project_name", projectName);
  formData.append("directory_path", directoryPath);
  formData.append("description", description);

  const response = await api.post("/ingest/from-path", formData);
  return response.data;
}

export async function getIngestStatus(projectName) {
  const response = await api.get(`/ingest/status/${projectName}`);
  return response.data;
}

export async function analyzeProject(projectName) {
  const response = await api.post("/analyze/", {
    project_name: projectName,
  });
  return response.data;
}

export async function getCachedAnalysis(projectName) {
  const response = await api.get(`/analyze/cached/${projectName}`);
  return response.data;
}

export async function generateTest(projectName, testDescription, additionalContext = "", pageUrl = "", loginConfig = {}) {
  const body = {
    project_name: projectName,
    test_description: testDescription,
    additional_context: additionalContext,
  };
  if (pageUrl) {
    body.page_url = pageUrl;
    if (loginConfig.login_url) body.login_url = loginConfig.login_url;
    if (loginConfig.login_username) body.login_username = loginConfig.login_username;
    if (loginConfig.login_password) body.login_password = loginConfig.login_password;
    if (loginConfig.username_selector) body.username_selector = loginConfig.username_selector;
    if (loginConfig.password_selector) body.password_selector = loginConfig.password_selector;
    if (loginConfig.submit_selector) body.submit_selector = loginConfig.submit_selector;
  }

  const response = await api.post("/generate/", body);
  return response.data;
}

export async function listProjects() {
  const response = await api.get("/projects");
  return response.data;
}

export async function deleteProject(projectName) {
  const response = await api.delete(`/projects/${projectName}`);
  return response.data;
}

export async function healthCheck() {
  const response = await api.get("/health");
  return response.data;
}

export async function detectUrls(projectName) {
  const response = await api.post("/scrape/from-project", {
    project_name: projectName,
  });
  return response.data;
}

export async function detectLoginInfo(projectName) {
  const response = await api.post("/scrape/detect-login", {
    project_name: projectName,
  });
  return response.data;
}

export default api;
