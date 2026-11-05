// Renders the nginx server block from security-headers.json, the one home of the CSP.
import security from "../security-headers.json" with { type: "json" };
const headers = { "Content-Security-Policy": security.csp, ...security.headers };
const lines = Object.entries(headers).map(
  ([name, value]) => `    add_header ${name} "${value}" always;`,
);

process.stdout.write(`server {
  listen \${PORT};
  root /usr/share/nginx/html;

  location /api/ {
    proxy_pass \${API_URL};
    proxy_set_header Host $host;
    proxy_set_header X-Request-ID $request_id;
  }

  location / {
${lines.join("\n")}
    try_files $uri /index.html;
  }
}
`);
