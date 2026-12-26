import smCrypto from 'sm-crypto'
import { pages, subPackages } from '@/pages.json'

import { isMpWeixin } from './platform'
import { ensureSecureRandomReady } from './secure-random'

/**
 * Get the sm2 module (makes sure that the secure random source is ready).
 *
 * sm-crypto >= 0.5.0 (fix for CVE-2026-73567) requires crypto.getRandomValues.
 * Mini programs and some other environments do not have this API. This project uses pnpm patch (patches/sm-crypto@0.5.8.patch)
 * to delay the initialization of the sm-crypto entropy pool until random bytes are needed, and secure-random.ts provides
 * a shim. Mini programs must therefore await this function before the first sm2 call, so that wx.getRandomValues
 * fills the pool with real random bytes. Browsers, Node, and other environments with a native globalThis.crypto are ready immediately.
 */
async function getSm2(): Promise<typeof smCrypto.sm2> {
  await ensureSecureRandomReady()
  return smCrypto.sm2
}

/**
 * Storage key of the server address set at runtime
 */
export const SERVER_BASE_URL_OVERRIDE_KEY = 'server_base_url_override'

/**
 * Set, clear, or get the server address set at runtime
 */
export function setServerBaseUrlOverride(url: string) {
  uni.setStorageSync(SERVER_BASE_URL_OVERRIDE_KEY, url)
}

export function clearServerBaseUrlOverride() {
  uni.removeStorageSync(SERVER_BASE_URL_OVERRIDE_KEY)
}

export function getServerBaseUrlOverride(): string | null {
  const value = uni.getStorageSync(SERVER_BASE_URL_OVERRIDE_KEY)
  return value || null
}

export function getLastPage() {
  // getCurrentPages() has at least 1 element, so no extra check is needed
  // const lastPage = getCurrentPages().at(-1)
  // The line above fails in builds for old Android versions, so use the one below [src/interceptions/prototype.ts did not fix it either]
  const pages = getCurrentPages()
  return pages[pages.length - 1]
}

/**
 * Get the path and redirectPath of the current page
 * path such as '/pages/login/index'
 * redirectPath such as '/pages/demo/base/route-interceptor'
 */
export function currRoute() {
  const lastPage = getLastPage()
  const currRoute = (lastPage as any).$page
  // console.log('lastPage.$page:', currRoute)
  // console.log('lastPage.$page.fullpath:', currRoute.fullPath)
  // console.log('lastPage.$page.options:', currRoute.options)
  // console.log('lastPage.options:', (lastPage as any).options)
  // Tests on several platforms show that only fullPath is reliable
  const { fullPath } = currRoute as { fullPath: string }
  // console.log(fullPath)
  // eg: /pages/login/index?redirect=%2Fpages%2Fdemo%2Fbase%2Froute-interceptor (mini program)
  // eg: /pages/login/index?redirect=%2Fpages%2Froute-interceptor%2Findex%3Fname%3Dfeige%26age%3D30(h5)
  return getUrlObj(fullPath)
}

function ensureDecodeURIComponent(url: string) {
  if (url.startsWith('%')) {
    return ensureDecodeURIComponent(decodeURIComponent(url))
  }
  return url
}
/**
 * Get the path and query from a url
 * For example, with the url: /pages/login/index?redirect=%2Fpages%2Fdemo%2Fbase%2Froute-interceptor
 * Result: {path: /pages/login/index, query: {redirect: /pages/demo/base/route-interceptor}}
 */
export function getUrlObj(url: string) {
  const [path, queryStr] = url.split('?')
  // console.log(path, queryStr)

  if (!queryStr) {
    return {
      path,
      query: {},
    }
  }
  const query: Record<string, string> = {}
  queryStr.split('&').forEach((item) => {
    const [key, value] = item.split('=')
    // console.log(key, value)
    query[key] = ensureDecodeURIComponent(value) // Always use decodeURIComponent here, which works for both H5 and WeChat
  })
  return { path, query }
}
/**
 * Get all pages that require a login, in the main package and subpackages
 * This is generic: pass a key to filter by. The default is needLogin, used together with route-block
 * Without a key, all pages are returned. With a key, pages are filtered by it
 */
export function getAllPages(key = 'needLogin') {
  // Main package
  const mainPages = pages
    .filter(page => !key || page[key])
    .map(page => ({
      ...page,
      path: `/${page.path}`,
    }))

  // Subpackages
  const subPages: any[] = []
  subPackages.forEach((subPageObj) => {
    // console.log(subPageObj)
    const { root } = subPageObj

    subPageObj.pages
      .filter(page => !key || page[key])
      .forEach((page: { path: string } & Record<string, any>) => {
        subPages.push({
          ...page,
          path: `/${root}/${page.path}`,
        })
      })
  })
  const result = [...mainPages, ...subPages]
  // console.log(`getAllPages by ${key} result: `, result)
  return result
}

/**
 * Get all pages that require a login, in the main package and subpackages
 * Only get the array of paths
 */
export const getNeedLoginPages = (): string[] => getAllPages('needLogin').map(page => page.path)

/**
 * Get all pages that require a login, in the main package and subpackages
 * Only get the array of paths
 */
export const needLoginPages: string[] = getAllPages('needLogin').map(page => page.path)

/**
 * Choose the baseUrl for the current environment of the WeChat mini program
 */
export function getEnvBaseUrl() {
  // If the user has set an override address, return it first
  const override = getServerBaseUrlOverride()
  if (override)
    return override

  // Base address of the requests (from env by default)
  let baseUrl = import.meta.env.VITE_SERVER_BASEURL

  // # If you need separate upload addresses for develop, trial, and release in WeChat mini programs, see the code below.
  const VITE_SERVER_BASEURL__WEIXIN_DEVELOP = 'https://ukw0y1.laf.run'
  const VITE_SERVER_BASEURL__WEIXIN_TRIAL = 'https://ukw0y1.laf.run'
  const VITE_SERVER_BASEURL__WEIXIN_RELEASE = 'https://ukw0y1.laf.run'

  // Environments of WeChat mini programs
  if (isMpWeixin) {
    const {
      miniProgram: { envVersion },
    } = uni.getAccountInfoSync()

    switch (envVersion) {
      case 'develop':
        baseUrl = VITE_SERVER_BASEURL__WEIXIN_DEVELOP || baseUrl
        break
      case 'trial':
        baseUrl = VITE_SERVER_BASEURL__WEIXIN_TRIAL || baseUrl
        break
      case 'release':
        baseUrl = VITE_SERVER_BASEURL__WEIXIN_RELEASE || baseUrl
        break
    }
  }

  return baseUrl
}

/**
 * Choose the UPLOAD_BASEURL for the current environment of the WeChat mini program
 */
export function getEnvBaseUploadUrl() {
  // Base address of the requests
  let baseUploadUrl = import.meta.env.VITE_UPLOAD_BASEURL

  const VITE_UPLOAD_BASEURL__WEIXIN_DEVELOP = 'https://ukw0y1.laf.run/upload'
  const VITE_UPLOAD_BASEURL__WEIXIN_TRIAL = 'https://ukw0y1.laf.run/upload'
  const VITE_UPLOAD_BASEURL__WEIXIN_RELEASE = 'https://ukw0y1.laf.run/upload'

  // Environments of WeChat mini programs
  if (isMpWeixin) {
    const {
      miniProgram: { envVersion },
    } = uni.getAccountInfoSync()

    switch (envVersion) {
      case 'develop':
        baseUploadUrl = VITE_UPLOAD_BASEURL__WEIXIN_DEVELOP || baseUploadUrl
        break
      case 'trial':
        baseUploadUrl = VITE_UPLOAD_BASEURL__WEIXIN_TRIAL || baseUploadUrl
        break
      case 'release':
        baseUploadUrl = VITE_UPLOAD_BASEURL__WEIXIN_RELEASE || baseUploadUrl
        break
    }
  }

  return baseUploadUrl
}

/**
 * Generate an SM2 key pair (hexadecimal)
 * @returns {Promise<object>} An object with the public and private key
 */
export async function generateSm2KeyPairHex() {
  // Generate the SM2 key pair with sm-crypto
  const sm2 = await getSm2()
  const keypair = sm2.generateKeyPairHex()

  return {
    publicKey: keypair.publicKey,
    privateKey: keypair.privateKey,
    clientPublicKey: keypair.publicKey, // Client public key
    clientPrivateKey: keypair.privateKey, // Client private key
  }
}

/**
 * Encrypt with the SM2 public key
 * @param {string} publicKey Public key (hexadecimal)
 * @param {string} plainText Plain text
 * @returns {Promise<string>} The encrypted text (hexadecimal)
 */
export async function sm2Encrypt(publicKey: string, plainText: string): Promise<string> {
  if (!publicKey) {
    throw new Error('The public key cannot be null or undefined')
  }

  if (!plainText) {
    throw new Error('The plain text cannot be empty')
  }

  const sm2 = await getSm2()
  // SM2 encryption. The prefix 04 marks an uncompressed public key
  const encrypted = sm2.doEncrypt(plainText, publicKey, 1)
  // Convert to hexadecimal (with the prefix 04, the same as the backend)
  const result = `04${encrypted}`

  return result
}

/**
 * Decrypt with the SM2 private key
 * @param {string} privateKey Private key (hexadecimal)
 * @param {string} cipherText Encrypted text (hexadecimal)
 * @returns {Promise<string>} The decrypted text (not used in this project right now, kept for later)
 */
export async function sm2Decrypt(privateKey: string, cipherText: string): Promise<string> {
  const sm2 = await getSm2()
  // Remove the prefix 04 (the same as the backend)
  const dataWithoutPrefix = cipherText.startsWith('04') ? cipherText.substring(2) : cipherText
  // SM2 decryption
  return sm2.doDecrypt(dataWithoutPrefix, privateKey, 1)
}

type AnyFunction = (...args: any[]) => any

interface DebouncedFunction extends AnyFunction {
  cancel: () => void
}

/**
 * Debounce function
 * @param fn Function to debounce
 * @param delay Delay in milliseconds. Default: 500ms
 * @param immediate Whether to run immediately. Default: false
 * @returns The debounced function
 */
export function debounce<T extends AnyFunction>(
  fn: T,
  delay = 500,
  immediate = false,
): DebouncedFunction {
  let timer: ReturnType<typeof setTimeout> | null = null

  const debounced = function (this: any, ...args: Parameters<T>) {
    if (timer) {
      clearTimeout(timer)
    }

    if (immediate && !timer) {
      fn.apply(this, args)
    }

    timer = setTimeout(() => {
      if (!immediate) {
        fn.apply(this, args)
      }
      timer = null
    }, delay)
  } as DebouncedFunction

  debounced.cancel = () => {
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
  }

  return debounced
}

type DeepCloneTarget = string | number | boolean | null | undefined | object

/**
 * Deep copy
 * @param target Object to copy
 * @returns The copied object
 */
export function deepClone<T extends DeepCloneTarget>(target: T): T {
  if (target === null || typeof target !== 'object') {
    return target
  }

  if (target instanceof Date) {
    return new Date(target.getTime()) as any
  }

  if (Array.isArray(target)) {
    return target.map(item => deepClone(item)) as any
  }

  if (target instanceof Object) {
    const clonedObj = {} as T
    for (const key in target) {
      if (Object.prototype.hasOwnProperty.call(target, key)) {
        (clonedObj as any)[key] = deepClone((target as any)[key])
      }
    }
    return clonedObj
  }

  return target
}
