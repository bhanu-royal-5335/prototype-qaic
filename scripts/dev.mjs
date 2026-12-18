import { spawn } from 'node:child_process';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const rootDir = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const isWin = process.platform === 'win32';
const pythonCmd = process.env.PYTHON || (isWin ? 'python' : 'python3');

const colors = {
  backend: '\x1b[36m',  // cyan
  frontend: '\x1b[35m', // magenta
  reset: '\x1b[0m',
};

function prefixStream(stream, label, target) {
  let buffer = '';
  const tag = `${colors[label]}[${label}]${colors.reset} `;
  stream.on('data', (chunk) => {
    buffer += chunk.toString();
    const lines = buffer.split(/\r?\n/);
    buffer = lines.pop() ?? '';
    for (const line of lines) {
      target.write(`${tag}${line}\n`);
    }
  });
  stream.on('end', () => {
    if (buffer.length > 0) {
      target.write(`${tag}${buffer}\n`);
      buffer = '';
    }
  });
}

function startProcess(label, command, args) {
  const child = spawn(command, args, {
    cwd: rootDir,
    stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, PYTHONUNBUFFERED: '1' },
  });
  prefixStream(child.stdout, label, process.stdout);
  prefixStream(child.stderr, label, process.stderr);
  return child;
}

const frontendCommand = process.env.npm_execpath
  ? [process.execPath, [process.env.npm_execpath, '--prefix', 'frontend', 'run', 'dev']]
  : isWin
    ? ['cmd.exe', ['/d', '/s', '/c', 'npm --prefix frontend run dev']]
    : ['npm', ['--prefix', 'frontend', 'run', 'dev']];

const processes = [
  {
    label: 'backend',
    child: startProcess('backend', pythonCmd, [
      '-m',
      'uvicorn',
      'backend.main:app',
      '--reload',
      '--host',
      '127.0.0.1',
      '--port',
      '8000',
    ]),
  },
  {
    label: 'frontend',
    child: startProcess('frontend', frontendCommand[0], frontendCommand[1]),
  },
];

let shuttingDown = false;

function killTree(child) {
  if (!child || child.exitCode !== null || child.killed) return;
  if (isWin && child.pid) {
    spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], {
      stdio: 'ignore',
    });
  } else {
    child.kill('SIGTERM');
  }
}

function shutdown(exitCode = 0) {
  if (shuttingDown) return;
  shuttingDown = true;
  for (const { child } of processes) {
    killTree(child);
  }
  setTimeout(() => process.exit(exitCode), 300).unref();
}

for (const { label, child } of processes) {
  child.on('error', (err) => {
    console.error(`[${label}] Failed to start: ${err.message}`);
    shutdown(1);
  });
  child.on('exit', (code, signal) => {
    if (!shuttingDown) {
      const reason = signal ? `signal ${signal}` : `code ${code ?? 0}`;
      console.log(`[${label}] Exited with ${reason}. Stopping remaining service...`);
      shutdown(code ?? 0);
    }
  });
}

process.on('SIGINT', () => shutdown(0));
process.on('SIGTERM', () => shutdown(0));

console.log('Starting backend (http://127.0.0.1:8000) and frontend (http://localhost:5173)...');
console.log('Press Ctrl+C to stop both.');
