/**
 * Provides crypto.getRandomValues for sm-crypto >= 0.5.0
 * (0.5.0 and later require a CSPRNG and throw an exception when the module loads without one, see CVE-2026-73567).
 *
 * How it works:
 * 1. Gets real random bytes in parallel chunks from the async CSPRNG API of the platform and fills a synchronous pool.
 *    Order of detection: wx → uni → my → tt → swan → ks → qq → jd → lark → xhs.
 *    The logic layer of the app has no CSPRNG,
 *    so the secure-random-bridge component returns the bytes through renderjs (registerRandomBridge as the fallback).
 * 2. The shim takes bytes from the pool synchronously. If there are not enough, it throws an error and never falls back to weak random numbers (fail-closed).
 * 3. pnpm patch delays the initialization of the sm-crypto entropy pool until random bytes are needed
 *    (patches/sm-crypto@0.5.8.patch), so it is enough to await
 *    ensureSecureRandomReady() before the first sm2 call.
 *
 * Platforms without any CSPRNG (such as Alipay and Baidu mini programs) reject, as expected.
 */
const CHUNK_SIZE = 64
const CHUNK_COUNT = 8
const LOW_WATER_MARK = 128

// Marks the shim itself, so that detection can tell it from the native version and a retry does not wrongly count as success
const SHIM_MARKER = Symbol('secureRandomShim')

// Bridge for the app, registered when the secure-random-bridge component is mounted
let bridgeProvider: ((length: number) => Promise<Uint8Array>) | null = null

export function registerRandomBridge(provider: (length: number) => Promise<Uint8Array>) {
  bridgeProvider = provider
}

/** Only unregister if this instance is still the registered one, so that an instance mounted later is not removed by mistake with several pages open */
export function unregisterRandomBridge(provider: (length: number) => Promise<Uint8Array>) {
  if (bridgeProvider === provider)
    bridgeProvider = null
}

let pool: number[] = []
let readyPromise: Promise<void> | null = null
let refillInFlight = false

function getGlobalObj(): Record<string, any> | null {
  // sm-crypto reads globalThis.crypto, so the shim must be on the same object
  if (typeof globalThis !== 'undefined')
    return globalThis as unknown as Record<string, any>
  return null
}

function hasNativeGetRandomValues(): boolean {
  try {
    // Check globalThis.crypto: Node, h5:ssr, and other environments have a native CSPRNG but no window
    const fn = getGlobalObj()?.crypto?.getRandomValues
    // Leave out the shim itself, otherwise a retry after a failure would wrongly count as success
    return typeof fn === 'function' && !(fn as any)[SHIM_MARKER]
  }
  catch {
    return false
  }
}

/**
 * Find the global object of the platform that has an async CSPRNG, in order of priority.
 * uni.getRandomValues is declared but not implemented, so it only comes after wx as a fallback.
 * The other platform objects are not declared in the TS types and are found through globalThis.
 * If such a platform adds an API with the same name later, it works automatically.
 */
function findRandomApi(): { name: string, api: any } | null {
  const globalObj = getGlobalObj()
  const candidates: Array<[string, any]> = [
    ['wx', typeof wx !== 'undefined' ? wx : null],
    ['uni', typeof uni !== 'undefined' ? uni : null],
    ['my', globalObj ? globalObj.my : null],
    ['tt', globalObj ? globalObj.tt : null],
    ['swan', globalObj ? globalObj.swan : null],
    ['ks', globalObj ? globalObj.ks : null],
    ['qq', globalObj ? globalObj.qq : null],
    ['jd', globalObj ? globalObj.jd : null],
    ['lark', globalObj ? globalObj.lark : null],
    ['xhs', globalObj ? globalObj.xhs : null],
  ]
  for (const [name, api] of candidates) {
    if (api && typeof api.getRandomValues === 'function')
      return { name, api }
  }
  return null
}

function fetchRandomChunk(length: number): Promise<Uint8Array> {
  return new Promise((resolve, reject) => {
    const found = findRandomApi()
    if (!found && !bridgeProvider) {
      reject(new Error(
        'This platform has no secure random numbers (getRandomValues), so SM2 encryption cannot run safely. '
        + 'Supported right now: WeChat mini programs (wx.getRandomValues), browsers, Node, '
        + 'and the app (renderjs bridge, the page must mount the secure-random-bridge component). '
        + 'Other mini program platforms have no CSPRNG API and are rejected on purpose (fail-closed). '
        + 'To support another one, extend findRandomApi in secure-random.ts.',
      ))
      return
    }
    if (found) {
      // If the platform API fails, neither success nor fail may be called. The timeout keeps readyPromise from deadlocking
      const timer = setTimeout(() => {
        reject(new Error(`${found.name}.getRandomValues timed out (no response in 5s)`))
      }, 5000)
      found.api.getRandomValues({
        length,
        success: (res: { randomValues: ArrayBuffer | Uint8Array | number[] }) => {
          clearTimeout(timer)
          resolve(new Uint8Array(res.randomValues))
        },
        fail: (err: unknown) => {
          clearTimeout(timer)
          reject(err instanceof Error ? err : new Error(`The getRandomValues call failed: ${JSON.stringify(err)}`))
        },
      })
      return
    }
    bridgeProvider!(length).then(resolve, (err: unknown) => {
      reject(err instanceof Error ? err : new Error(`Failed to get random values through the renderjs bridge: ${String(err)}`))
    })
  })
}

async function refillPool(totalLength: number): Promise<void> {
  const chunks = await Promise.all(
    Array.from({ length: Math.ceil(totalLength / CHUNK_SIZE) }, () => fetchRandomChunk(CHUNK_SIZE)),
  )
  for (const chunk of chunks) {
    for (let i = 0; i < chunk.length; i++)
      pool.push(chunk[i])
  }
}

function scheduleRefill() {
  if (refillInFlight)
    return
  refillInFlight = true
  refillPool(256)
    .catch((err) => {
      // If refilling fails, only log a warning. While the pool has enough bytes nothing happens, and once it is empty getRandomValues throws an error
      console.warn('[secure-random] Failed to refill the random number pool', err)
    })
    .finally(() => {
      refillInFlight = false
    })
}

function createGetRandomValues<T extends ArrayBufferView>(array: T): T {
  // Copy byte by byte, which also supports Uint16Array, Uint32Array, and other views
  const view = array as unknown as ArrayBufferView
  const bytes = new Uint8Array(view.buffer, view.byteOffset, view.byteLength)
  if (pool.length < bytes.length) {
    scheduleRefill()
    throw new Error('The secure random number pool is not ready or is used up. Wait for ensureSecureRandomReady() first')
  }
  for (let i = 0; i < bytes.length; i++)
    bytes[i] = pool[i]
  pool = pool.slice(bytes.length)
  if (pool.length < LOW_WATER_MARK)
    scheduleRefill()
  return array
}

;(createGetRandomValues as any)[SHIM_MARKER] = true

function installShim() {
  const globalObj = getGlobalObj()
  if (!globalObj)
    throw new Error('No global object found, so the crypto.getRandomValues shim cannot be installed')

  if (globalObj.crypto && typeof globalObj.crypto.getRandomValues === 'function')
    return

  if (globalObj.crypto) {
    // Only add the missing method and keep the other members of crypto. defineProperty avoids errors with read-only accessors
    Object.defineProperty(globalObj.crypto, 'getRandomValues', {
      value: createGetRandomValues,
      configurable: true,
      writable: true,
    })
  }
  else {
    globalObj.crypto = { getRandomValues: createGetRandomValues }
  }
}

/**
 * Makes sure that the secure random source is available (await this before the first sm2 call).
 * Environments with native support are ready immediately. Others install the shim and fill the pool.
 * Environments without a CSPRNG reject, and the caller fails closed.
 */
export function ensureSecureRandomReady(): Promise<void> {
  if (hasNativeGetRandomValues())
    return Promise.resolve()
  if (!readyPromise) {
    readyPromise = (async () => {
      installShim()
      await refillPool(CHUNK_SIZE * CHUNK_COUNT)
    })().catch((err) => {
      // Reset after a failure, so that it can be tried again
      readyPromise = null
      throw err
    })
  }
  return readyPromise
}
