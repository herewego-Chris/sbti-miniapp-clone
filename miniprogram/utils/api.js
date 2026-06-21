const API_BASE_URL = 'http://127.0.0.1:5050';

function request(path, options = {}) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${API_BASE_URL}${path}`,
      method: options.method || 'GET',
      data: options.data || {},
      timeout: options.timeout || 5000,
      header: {
        'content-type': 'application/json',
      },
      success: (res) => {
        const data = res.data || {};
        if (res.statusCode >= 200 && res.statusCode < 300 && data.ok !== false) {
          resolve(data);
          return;
        }
        reject(new Error(data.error || `请求失败：${res.statusCode}`));
      },
      fail: (err) => {
        reject(new Error(err && err.errMsg ? err.errMsg : '网络请求失败'));
      },
    });
  });
}

function checkHealth() {
  return request('/api/health');
}

function saveResult(payload) {
  return request('/api/results', {
    method: 'POST',
    data: payload,
  });
}

function fetchResults(limit = 10) {
  return request(`/api/results?limit=${limit}`);
}

function fetchStats() {
  return request('/api/stats');
}

function submitFeedback(payload) {
  return request('/api/feedback', {
    method: 'POST',
    data: payload,
  });
}

module.exports = {
  API_BASE_URL,
  checkHealth,
  saveResult,
  fetchResults,
  fetchStats,
  submitFeedback,
};
