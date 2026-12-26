/// <reference types="vite/client" />
/// <reference types="vite-svg-loader" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'

  const component: DefineComponent<{}, {}, any>
  export default component
}

interface ImportMetaEnv {
  /** Site title and app name */
  readonly VITE_APP_TITLE: string
  /** Server port */
  readonly VITE_SERVER_PORT: string
  /** Address of the backend API */
  readonly VITE_SERVER_BASEURL: string
  /** Whether H5 needs a proxy */
  readonly VITE_APP_PROXY: 'true' | 'false'
  /** Prefix, if H5 needs a proxy */
  readonly VITE_APP_PROXY_PREFIX: string // Usually /api
  /** Address for uploading images */
  readonly VITE_UPLOAD_BASEURL: string
  /** Whether to remove console statements */
  readonly VITE_DELETE_CONSOLE: string
  // More environment variables...
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

declare const __VITE_APP_PROXY__: 'true' | 'false'
declare const __UNI_PLATFORM__: 'app' | 'h5' | 'mp-alipay' | 'mp-baidu' | 'mp-kuaishou' | 'mp-lark' | 'mp-qq' | 'mp-tiktok' | 'mp-weixin' | 'mp-xiaochengxu'
