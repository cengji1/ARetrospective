/*
 * 文件说明：统一请求客户端。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

/**
 * Shared API client with local mock toggle and admin token support.
 */

export function shouldUseMock(): boolean {  // 定义 shouldUseMock 函数，把这段可复用处理逻辑集中封装。
  const envValue = String(import.meta.env.VITE_USE_MOCK ?? '')  // 定义 envValue，保存当前模块需要的配置、数据或中间结果。
    .trim() // 调用这行代码对应的处理能力，推进当前业务流程。
    .toLowerCase(); // 调用这行代码对应的处理能力，推进当前业务流程。

  if (envValue === 'false') {  // 判断 (envValue === 'false') ，决定是否进入这个处理分支。
    if (localStorage.getItem('USE_MOCK') === 'true') {  // 判断 (localStorage.getItem('USE_MOCK') === 'true') ，决定是否进入这个处理分支。
      localStorage.removeItem('USE_MOCK'); // 调用这行代码对应的处理能力，推进当前业务流程。
    }
    return false;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const override = localStorage.getItem('USE_MOCK');  // 定义 override，保存当前模块需要的配置、数据或中间结果。
  if (override !== null) {  // 判断 (override !== null) ，决定是否进入这个处理分支。
    return override === 'true';  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  return envValue === 'true';  // 返回当前函数的处理结果或页面要渲染的结构。
}

export function setUseMock(value: boolean): void {  // 定义 setUseMock 函数，把这段可复用处理逻辑集中封装。
  localStorage.setItem('USE_MOCK', String(value)); // 调用这行代码对应的处理能力，推进当前业务流程。
}

const ADMIN_TOKEN_STORAGE_KEY = 'ADMIN_ACCESS_TOKEN';  // 定义 ADMIN_TOKEN_STORAGE_KEY，保存当前模块需要的配置、数据或中间结果。
export const ADMIN_TOKEN_CHANGED_EVENT = 'admin-token-changed';  // 定义 ADMIN_TOKEN_CHANGED_EVENT，保存当前模块需要的配置、数据或中间结果。
const TOKEN_PROTECTED_PREFIXES = ['/api/admin', '/api/user'];  // 定义 TOKEN_PROTECTED_PREFIXES，保存当前模块需要的配置、数据或中间结果。
const TOKEN_PROTECTED_PATHS = new Set(['/api/system/newsnow-settings']);  // 定义 TOKEN_PROTECTED_PATHS，保存当前模块需要的配置、数据或中间结果。

function normalizePathname(path: string): string {  // 定义 normalizePathname 函数，把这段可复用处理逻辑集中封装。
  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    return new URL(path, window.location.origin).pathname;  // 返回当前函数的处理结果或页面要渲染的结构。
  } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    return path;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
}

function requiresAdminToken(path: string): boolean {  // 定义 requiresAdminToken 函数，把这段可复用处理逻辑集中封装。
  const pathname = normalizePathname(path);  // 定义 pathname，保存当前模块需要的配置、数据或中间结果。
  return (  // 返回当前函数的处理结果或页面要渲染的结构。
    TOKEN_PROTECTED_PREFIXES.some((prefix) => pathname.startsWith(prefix)) || // 调用这行代码对应的处理能力，推进当前业务流程。
    TOKEN_PROTECTED_PATHS.has(pathname) // 调用这行代码对应的处理能力，推进当前业务流程。
  );
}

export function getAdminToken(): string {  // 定义 getAdminToken 函数，把这段可复用处理逻辑集中封装。
  return localStorage.getItem(ADMIN_TOKEN_STORAGE_KEY)?.trim() || '';  // 返回当前函数的处理结果或页面要渲染的结构。
}

export function hasAdminToken(): boolean {  // 定义 hasAdminToken 函数，把这段可复用处理逻辑集中封装。
  return getAdminToken().length > 0;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export function setAdminToken(token: string): void {  // 定义 setAdminToken 函数，把这段可复用处理逻辑集中封装。
  const normalized = token.trim();  // 定义 normalized，保存当前模块需要的配置、数据或中间结果。
  if (!normalized) {  // 判断 (!normalized) ，决定是否进入这个处理分支。
    localStorage.removeItem(ADMIN_TOKEN_STORAGE_KEY); // 调用这行代码对应的处理能力，推进当前业务流程。
    window.dispatchEvent(new Event(ADMIN_TOKEN_CHANGED_EVENT)); // 调用这行代码对应的处理能力，推进当前业务流程。
    return; // 返回计算或组装后的结果，交给调用方继续使用。
  }

  localStorage.setItem(ADMIN_TOKEN_STORAGE_KEY, normalized); // 调用这行代码对应的处理能力，推进当前业务流程。
  window.dispatchEvent(new Event(ADMIN_TOKEN_CHANGED_EVENT)); // 调用这行代码对应的处理能力，推进当前业务流程。
}

export function clearAdminToken(): void {  // 定义 clearAdminToken 函数，把这段可复用处理逻辑集中封装。
  localStorage.removeItem(ADMIN_TOKEN_STORAGE_KEY); // 调用这行代码对应的处理能力，推进当前业务流程。
  window.dispatchEvent(new Event(ADMIN_TOKEN_CHANGED_EVENT)); // 调用这行代码对应的处理能力，推进当前业务流程。
}

type QueryParams = Record<string, string | number | boolean | null | undefined>;  // 定义 QueryParams 类型，约束这类数据的字段结构。
type RequestOptions = {  // 定义 RequestOptions 类型，约束这类数据的字段结构。
  signal?: AbortSignal; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  timeoutMs?: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

export type ApiErrorKind = 'network' | 'http' | 'business' | 'parse';  // 定义 ApiErrorKind 类型，约束这类数据的字段结构。
const DEFAULT_TIMEOUT_MS = 15_000;  // 定义 DEFAULT_TIMEOUT_MS，保存当前模块需要的配置、数据或中间结果。

export class ApiClientError extends Error { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  status?: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  kind: ApiErrorKind; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rawTextSnippet?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。

  constructor( // 调用这行代码对应的处理能力，推进当前业务流程。
    message: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    options: { kind: ApiErrorKind; status?: number; rawTextSnippet?: string }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    super(message); // 调用这行代码对应的处理能力，推进当前业务流程。
    this.name = 'ApiClientError'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    this.kind = options.kind; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    this.status = options.status; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    this.rawTextSnippet = options.rawTextSnippet; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  }
}

export function isAuthError(error: unknown): boolean {  // 定义 isAuthError 函数，把这段可复用处理逻辑集中封装。
  return error instanceof ApiClientError && (error.status === 401 || error.status === 403);  // 返回当前函数的处理结果或页面要渲染的结构。
}

function buildUrl(path: string, params?: QueryParams): string {  // 定义 buildUrl 函数，把这段可复用处理逻辑集中封装。
  const envBase = String(import.meta.env.VITE_API_BASE || '').trim();  // 定义 envBase，保存当前模块需要的配置、数据或中间结果。
  let base = envBase;  // 定义可变变量 base，后续逻辑会根据情况更新它。

  if (!base && typeof window !== 'undefined') {  // 判断 (!base && typeof window !== 'undefined') ，决定是否进入这个处理分支。
    const { protocol, hostname, port } = window.location; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    const isLocalHost = hostname === '127.0.0.1' || hostname === 'localhost';  // 定义 isLocalHost，保存当前模块需要的配置、数据或中间结果。
    if (isLocalHost && port && port !== '8000') {  // 判断 (isLocalHost && port && port !== '8000') ，决定是否进入这个处理分支。
      base = `${protocol}//${hostname}:8000`;  // 定义 base，保存当前模块需要的配置、数据或中间结果。
    }
  }

  const url = new URL(path, base || window.location.origin);  // 定义 url，保存当前模块需要的配置、数据或中间结果。
  if (params) {  // 判断 (params) ，决定是否进入这个处理分支。
    Object.entries(params).forEach(([key, value]) => { // 遍历集合中的每一项，逐条完成后续处理。
      if (value !== undefined && value !== null && value !== '') {  // 判断 (value !== undefined && value !== null && value !== '') ，决定是否进入这个处理分支。
        url.searchParams.set(key, String(value)); // 调用这行代码对应的处理能力，推进当前业务流程。
      }
    });
  }
  return url.toString();  // 返回当前函数的处理结果或页面要渲染的结构。
}

function safeParseJson(text: string): Record<string, unknown> | null {  // 定义 safeParseJson 函数，把这段可复用处理逻辑集中封装。
  if (!text.trim()) {  // 判断 (!text.trim()) ，决定是否进入这个处理分支。
    return null;  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    return JSON.parse(text) as Record<string, unknown>;  // 返回当前函数的处理结果或页面要渲染的结构。
  } catch { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    return null;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
}

async function apiRequest<T>(  // 定义 apiRequest 函数，把这段可复用处理逻辑集中封装。
  method: 'GET' | 'POST' | 'PUT' | 'DELETE', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  path: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  options?: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    params?: QueryParams; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    body?: unknown; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  } & RequestOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<T> {  // 渲染 <T> 元素或组件，组成当前页面的一部分界面。
  const url = buildUrl(path, options?.params);  // 定义 url，保存当前模块需要的配置、数据或中间结果。
  const controller = new AbortController();  // 定义 controller，保存当前模块需要的配置、数据或中间结果。
  const timeoutMs = Math.max(1_000, options?.timeoutMs ?? DEFAULT_TIMEOUT_MS);  // 定义 timeoutMs，保存当前模块需要的配置、数据或中间结果。

  let didTimeout = false;  // 定义可变变量 didTimeout，后续逻辑会根据情况更新它。
  let abortedByCaller = false;  // 定义可变变量 abortedByCaller，后续逻辑会根据情况更新它。
  let removeAbortListener: (() => void) | null = null;  // 定义 removeAbortListener 函数或组件，封装这部分 UI 或业务处理。

  if (options?.signal) {  // 判断 (options?.signal) ，决定是否进入这个处理分支。
    const forwardAbort = () => {  // 定义 forwardAbort 函数或组件，封装这部分 UI 或业务处理。
      abortedByCaller = true;  // 定义 abortedByCaller，保存当前模块需要的配置、数据或中间结果。
      controller.abort(); // 调用这行代码对应的处理能力，推进当前业务流程。
    };

    if (options.signal.aborted) {  // 判断 (options.signal.aborted) ，决定是否进入这个处理分支。
      forwardAbort(); // 调用这行代码对应的处理能力，推进当前业务流程。
    } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
      options.signal.addEventListener('abort', forwardAbort, { once: true }); // 调用这行代码对应的处理能力，推进当前业务流程。
      removeAbortListener = () => {  // 定义 removeAbortListener 函数或组件，封装这部分 UI 或业务处理。
        options.signal?.removeEventListener('abort', forwardAbort); // 调用这行代码对应的处理能力，推进当前业务流程。
      };
    }
  }

  const timeoutId = window.setTimeout(() => {  // 定义 timeoutId 函数或组件，封装这部分 UI 或业务处理。
    didTimeout = true;  // 定义 didTimeout，保存当前模块需要的配置、数据或中间结果。
    controller.abort(); // 调用这行代码对应的处理能力，推进当前业务流程。
  }, timeoutMs); // 执行当前语句，完成该位置对应的数据处理或流程控制。

  const init: RequestInit = {  // 定义 init，保存当前模块需要的配置、数据或中间结果。
    method, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    headers: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
      'Content-Type': 'application/json', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    },
    signal: controller.signal, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };

  const adminToken = requiresAdminToken(path) ? getAdminToken() : '';  // 定义 adminToken，保存当前模块需要的配置、数据或中间结果。
  if (adminToken) {  // 判断 (adminToken) ，决定是否进入这个处理分支。
    (init.headers as Record<string, string>).Authorization = `Bearer ${adminToken}`;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  }

  if (options?.body !== undefined) {  // 判断 (options?.body !== undefined) ，决定是否进入这个处理分支。
    init.body = JSON.stringify(options.body); // 调用这行代码对应的处理能力，推进当前业务流程。
  }

  let response: Response;  // 定义可变变量 response，后续逻辑会根据情况更新它。
  try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
    response = await fetch(url, init);  // 定义 response，保存当前模块需要的配置、数据或中间结果。
  } catch (error) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    window.clearTimeout(timeoutId); // 调用这行代码对应的处理能力，推进当前业务流程。
    removeAbortListener?.(); // 执行当前语句，完成该位置对应的数据处理或流程控制。

    let message = error instanceof Error ? error.message : 'Network request failed';  // 定义可变变量 message，后续逻辑会根据情况更新它。
    if (didTimeout) {  // 判断 (didTimeout) ，决定是否进入这个处理分支。
      message = `Request timed out after ${timeoutMs}ms`;  // 定义 message，保存当前模块需要的配置、数据或中间结果。
    } else if (abortedByCaller) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
      message = 'Request was aborted';  // 定义 message，保存当前模块需要的配置、数据或中间结果。
    }

    throw new ApiClientError(message, { kind: 'network' }); // 调用这行代码对应的处理能力，推进当前业务流程。
  }

  window.clearTimeout(timeoutId); // 调用这行代码对应的处理能力，推进当前业务流程。
  removeAbortListener?.(); // 执行当前语句，完成该位置对应的数据处理或流程控制。

  const text = await response.text();  // 定义 text，保存当前模块需要的配置、数据或中间结果。
  const parsed = safeParseJson(text);  // 定义 parsed，保存当前模块需要的配置、数据或中间结果。
  const snippet = text.slice(0, 200);  // 定义 snippet，保存当前模块需要的配置、数据或中间结果。

  if (!response.ok) {  // 判断 (!response.ok) ，决定是否进入这个处理分支。
    const message = (parsed?.message as string) || `API ${path} returned ${response.status}`;  // 定义 message，保存当前模块需要的配置、数据或中间结果。
    throw new ApiClientError(message, { // 调用这行代码对应的处理能力，推进当前业务流程。
      kind: 'http', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      status: response.status, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      rawTextSnippet: snippet || undefined, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    });
  }

  if (!parsed) {  // 判断 (!parsed) ，决定是否进入这个处理分支。
    throw new ApiClientError(`API ${path} returned a non-JSON response`, { // 调用这行代码对应的处理能力，推进当前业务流程。
      kind: 'parse', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      status: response.status, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      rawTextSnippet: snippet || undefined, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    });
  }

  if (parsed.code !== undefined && parsed.code !== 0) {  // 判断 (parsed.code !== undefined && parsed.code !== 0) ，决定是否进入这个处理分支。
    throw new ApiClientError( // 调用这行代码对应的处理能力，推进当前业务流程。
      (parsed.message as string) || `API business error code=${String(parsed.code)}`, // 调用这行代码对应的处理能力，推进当前业务流程。
      {
        kind: 'business', // 执行当前语句，完成该位置对应的数据处理或流程控制。
        status: response.status, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        rawTextSnippet: snippet || undefined, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      },
    );
  }

  return (parsed.data !== undefined ? parsed.data : parsed) as T;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function apiGet<T>(  // 定义 apiGet 函数，把这段可复用处理逻辑集中封装。
  path: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  params?: QueryParams, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  requestOptions?: RequestOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<T> {  // 渲染 <T> 元素或组件，组成当前页面的一部分界面。
  return apiRequest<T>('GET', path, { params, ...requestOptions });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function apiPost<T>(  // 定义 apiPost 函数，把这段可复用处理逻辑集中封装。
  path: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  body?: unknown, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  params?: QueryParams, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  requestOptions?: RequestOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<T> {  // 渲染 <T> 元素或组件，组成当前页面的一部分界面。
  return apiRequest<T>('POST', path, { body, params, ...requestOptions });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function apiPut<T>(  // 定义 apiPut 函数，把这段可复用处理逻辑集中封装。
  path: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  body?: unknown, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  params?: QueryParams, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  requestOptions?: RequestOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<T> {  // 渲染 <T> 元素或组件，组成当前页面的一部分界面。
  return apiRequest<T>('PUT', path, { body, params, ...requestOptions });  // 返回当前函数的处理结果或页面要渲染的结构。
}

export async function apiDelete<T>(  // 定义 apiDelete 函数，把这段可复用处理逻辑集中封装。
  path: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  params?: QueryParams, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  requestOptions?: RequestOptions, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): Promise<T> {  // 渲染 <T> 元素或组件，组成当前页面的一部分界面。
  return apiRequest<T>('DELETE', path, { params, ...requestOptions });  // 返回当前函数的处理结果或页面要渲染的结构。
}
