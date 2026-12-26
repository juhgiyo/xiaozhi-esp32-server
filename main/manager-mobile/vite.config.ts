import path from 'node:path'
import process from 'node:process'
import Uni from '@dcloudio/vite-plugin-uni'
import Components from '@uni-helper/vite-plugin-uni-components'
// @see https://uni-helper.js.org/vite-plugin-uni-layouts
import UniLayouts from '@uni-helper/vite-plugin-uni-layouts'
// @see https://github.com/uni-helper/vite-plugin-uni-manifest
import UniManifest from '@uni-helper/vite-plugin-uni-manifest'
// @see https://uni-helper.js.org/vite-plugin-uni-pages
import UniPages from '@uni-helper/vite-plugin-uni-pages'
// @see https://github.com/uni-helper/vite-plugin-uni-platform
// Must be used together with the @uni-helper/vite-plugin-uni-pages plugin
import UniPlatform from '@uni-helper/vite-plugin-uni-platform'
/**
 * Subpackage optimization, async module calls and component references across packages
 * @see https://github.com/uni-ku/bundle-optimizer
 */
import Optimization from '@uni-ku/bundle-optimizer'
import dayjs from 'dayjs'
import { visualizer } from 'rollup-plugin-visualizer'
import AutoImport from 'unplugin-auto-import/vite'
import { defineConfig, loadEnv } from 'vite'
import ViteRestart from 'vite-plugin-restart'

// https://vitejs.dev/config/
export default async ({ command, mode }) => {
  // @see https://unocss.dev/
  const UnoCSS = (await import('unocss/vite')).default
  // console.log(mode === process.env.NODE_ENV) // true

  // mode: production or development
  console.log('command, mode -> ', command, mode)
  // pnpm dev:h5 gives => serve development
  // pnpm build:h5 gives => build production
  // pnpm dev:mp-weixin gives => build development (note: the command is build)
  // pnpm build:mp-weixin gives => build production
  // pnpm dev:app gives => build development (note: the command is build)
  // pnpm build:app gives => build production
  // The dev and build commands can use the variables in .env.development and .env.production

  const { UNI_PLATFORM } = process.env
  console.log('UNI_PLATFORM -> ', UNI_PLATFORM) // Gives mp-weixin, h5, app, and so on

  const env = loadEnv(mode, path.resolve(process.cwd(), 'env'))
  const {
    VITE_APP_PORT,
    VITE_SERVER_BASEURL,
    VITE_DELETE_CONSOLE,
    VITE_SHOW_SOURCEMAP,
    VITE_APP_PUBLIC_BASE,
    VITE_APP_PROXY,
    VITE_APP_PROXY_PREFIX,
  } = env
  console.log('Environment variables env -> ', env)

  return defineConfig({
    envDir: './env', // Custom env directory
    base: VITE_APP_PUBLIC_BASE,
    plugins: [
      UniPages({
        exclude: ['**/components/**/**.*'],
        // homePage is set with type="home" in the route-block of a vue file
        // The pages directory is src/pages. Subpackages cannot be inside the pages directory
        subPackages: ['src/pages-sub'], // an array that can hold several entries, but not directories inside pages
        dts: 'src/types/uni-pages.d.ts',
      }),
      UniLayouts(),
      UniPlatform(),
      UniManifest(),
      // UniXXX must come before Uni
      {
        // Temporary fix for a compile BUG in the official @dcloudio/uni-mp-compiler
        // See the github issue: https://github.com/dcloudio/uni-app/issues/4952
        // Custom plugin that turns off devToolsEnabled of the vite:vue plugin and forces inline to true when vue templates are compiled
        name: 'fix-vite-plugin-vue',
        configResolved(config) {
          const plugin = config.plugins.find(p => p.name === 'vite:vue')
          if (plugin && plugin.api && plugin.api.options) {
            plugin.api.options.devToolsEnabled = false
          }
        },
      },
      UnoCSS(),
      AutoImport({
        imports: ['vue', 'uni-app'],
        dts: 'src/types/auto-import.d.ts',
        dirs: ['src/hooks'], // import hooks automatically
        vueTemplate: true, // default false
      }),
      // The Optimization plugin needs the page.json file, so it must run after the UniPages plugin
      Optimization({
        enable: {
          'optimization': true,
          'async-import': true,
          'async-component': true,
        },
        dts: {
          base: 'src/types',
        },
        logger: false,
      }),

      ViteRestart({
        // With this plugin, changes to vite.config.js take effect without a restart
        restart: ['vite.config.js'],
      }),
      // Add BUILD_TIME and BUILD_BRANCH in H5
      UNI_PLATFORM === 'h5' && {
        name: 'html-transform',
        transformIndexHtml(html) {
          return html.replace('%BUILD_TIME%', dayjs().format('YYYY-MM-DD HH:mm:ss'))
        },
      },
      // Bundle analyzer, only opens for H5 in production
      UNI_PLATFORM === 'h5'
      && mode === 'production'
      && visualizer({
        filename: './node_modules/.cache/visualizer/stats.html',
        open: false,
        gzipSize: true,
        brotliSize: true,
      }),
      // Only use the copyNativeRes plugin on the app platform
      // UNI_PLATFORM === 'app' && copyNativeRes(),
      Components({
        extensions: ['vue'],
        deep: true, // whether to scan subdirectories recursively
        directoryAsNamespace: false, // whether to use the directory name as a prefix. If true, component names are directory name + component name
        dts: 'src/types/components.d.ts', // path of the generated type declarations (for TypeScript)
      }),
      Uni(),
    ],
    define: {
      __UNI_PLATFORM__: JSON.stringify(UNI_PLATFORM),
      __VITE_APP_PROXY__: JSON.stringify(VITE_APP_PROXY),
    },
    css: {
      postcss: {
        plugins: [
          // autoprefixer({
          //   // Target browsers
          //   overrideBrowserslist: ['> 1%', 'last 2 versions'],
          // }),
        ],
      },
    },

    resolve: {
      alias: {
        '@': path.join(process.cwd(), './src'),
        '@img': path.join(process.cwd(), './src/static/images'),
      },
    },
    server: {
      host: '0.0.0.0',
      hmr: true,
      port: Number.parseInt(VITE_APP_PORT, 10),
      // Only applies to H5. Other platforms use build and not devServer
      proxy: JSON.parse(VITE_APP_PROXY) && VITE_SERVER_BASEURL
        ? {
            [VITE_APP_PROXY_PREFIX]: {
              target: VITE_SERVER_BASEURL,
              changeOrigin: true,
              rewrite: path => path.replace(new RegExp(`^${VITE_APP_PROXY_PREFIX}`), ''),
            },
          }
        : undefined,
    },
    esbuild: {
      drop: VITE_DELETE_CONSOLE === 'true' ? ['console', 'debugger'] : ['debugger'],
    },
    build: {
      sourcemap: false,
      // Makes debugging outside of H5 easier
      // sourcemap: VITE_SHOW_SOURCEMAP === 'true', // false by default
      target: 'es6',
      // No compression in development
      minify: mode === 'development' ? false : 'esbuild',

    },
  })
}
