// Vercel Serverless Proxy for KNOX AI
// Keeps KNOX_BACKEND_URL and KNOX_API_KEY strictly server-side.

const rateLimitMap = new Map();
const WINDOW_MS = 60_000;
const MAX_REQ = 30;

export default async function handler(req, res) {
  const ip = (req.headers['x-forwarded-for'] || 'unknown').split(',')[0].trim();
  const now = Date.now();
  const entry = rateLimitMap.get(ip) || { count: 0, resetAt: now + WINDOW_MS };
  if (now > entry.resetAt) {
    entry.count = 0;
    entry.resetAt = now + WINDOW_MS;
  }
  entry.count += 1;
  rateLimitMap.set(ip, entry);
  if (entry.count > MAX_REQ) {
    return res.status(429).json({ detail: 'Rate limit exceeded. Try again in 1 minute.' });
  }

  const backendUrl = (process.env.KNOX_BACKEND_URL || '').replace(/\/$/, '');
  const apiKey = process.env.KNOX_API_KEY || '';
  const requiredUserToken = process.env.KNOX_USER_TOKEN || '';

  if (!backendUrl) {
    return res.status(500).json({ detail: 'KNOX_BACKEND_URL is not configured on Vercel.' });
  }

  const targetPath = String(req.query.path || '/health');
  const allowedPaths = ['/health', '/documents', '/chat', '/compare', '/conflicts', '/knowledge-graph', '/insights'];
  if (!allowedPaths.includes(targetPath)) {
    return res.status(403).json({ detail: 'Endpoint not allowed via proxy.' });
  }

  if (targetPath !== '/health') {
    if (!requiredUserToken) {
      return res.status(500).json({ detail: 'Server authentication not configured (KNOX_USER_TOKEN missing).' });
    }
    const userToken = req.headers['x-knox-user-token'] || '';
    if (userToken !== requiredUserToken) {
      return res.status(401).json({ detail: 'Unauthorized: invalid or missing user token.' });
    }
  }

  const upstreamHeaders = {};
  if (apiKey) upstreamHeaders['X-KNOX-API-KEY'] = apiKey;
  if (req.headers['content-type']) upstreamHeaders['Content-Type'] = req.headers['content-type'];

  const fetchOpts = { method: req.method, headers: upstreamHeaders };
  if (req.method !== 'GET' && req.method !== 'HEAD' && req.body) {
    fetchOpts.body = typeof req.body === 'string' ? req.body : JSON.stringify(req.body);
  }

  const upstream = await fetch(`${backendUrl}${targetPath}`, fetchOpts);
  const data = await upstream.text();
  res.status(upstream.status).setHeader('Content-Type', 'application/json').send(data);
}

