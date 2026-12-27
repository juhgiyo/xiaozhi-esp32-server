## Console Mobile Edition (manager-mobile)
A cross-platform mobile management app based on uni-app v3 + Vue 3 + Vite, supporting App (Android & iOS) and WeChat Mini Program.

### Platform compatibility

| H5 | iOS | Android | WeChat Mini Program |
| -- | --- | ------- | ------------------- | 
| √  | √   | √       | √                   | 

Note: UI components vary slightly in how well they adapt to each platform. Refer to the documentation of the component library.

### Development requirements
- Node >= 18
- pnpm >= 7.30 (we recommend `pnpm@10.x` as declared in the project)
- Optional: HBuilderX (App debugging/packaging), WeChat DevTools (WeChat Mini Program)

### Quick start
1) Configure the environment variables
   - Copy `env/.env.example` to `env/.env.development`
   - Change the settings to suit your setup (especially `VITE_SERVER_BASEURL`, `VITE_UNI_APPID`, and `VITE_WX_APPID`)

2) Install the dependencies

```bash
pnpm i
```

3) Local development (hot reload)
- H5: `pnpm dev:h5`, then check the startup log for the IP and port
- WeChat Mini Program: `pnpm dev:mp` or `pnpm dev:mp-weixin`, then import `dist/dev/mp-weixin` with WeChat DevTools
- App: Import `manager-mobile` with HBuilderX, then follow the tutorial below to run it

### Environment variables and configuration
The project keeps its environment files in a custom `env` directory, named according to the Vite convention: `.env.development`, `.env.production`, and so on.

Key variables (partial list):
- VITE_APP_TITLE: App name (written to `manifest.config.ts`)
- VITE_UNI_APPID: uni-app appid (App)
- VITE_WX_APPID: WeChat Mini Program appid (mp-weixin)
- VITE_FALLBACK_LOCALE: Default language, such as `zh-Hans`
- VITE_SERVER_BASEURL: Base address of the server (baseURL for HTTP requests), ending with `/xiaozhi`. Empty by default: the app then asks for the address before login
- VITE_DELETE_CONSOLE: Whether to remove console calls when building (`true`/`false`)
- VITE_SHOW_SOURCEMAP: Whether to generate a sourcemap (off by default)
- VITE_LOGIN_URL: Path of the login page to redirect to when not logged in (used by the route interceptor)

Example (`env/.env.development`):
```env
VITE_APP_TITLE=Xiaozhi
VITE_FALLBACK_LOCALE=zh-Hans
VITE_UNI_APPID=
VITE_WX_APPID=

VITE_SERVER_BASEURL=http://localhost:8080

VITE_DELETE_CONSOLE=false
VITE_SHOW_SOURCEMAP=false
VITE_LOGIN_URL=/pages/login/index
```

Notes:
- `manifest.config.ts` reads the title, appid, language, and other settings from `env`.

### Important notes
⚠️ **Settings you must change before deploying:**

1. **App ID configuration**
   - `VITE_UNI_APPID`: Create an app in the [DCloud developer center](https://dev.dcloud.net.cn/) to get an AppID
   - `VITE_WX_APPID`: Register a mini program on the [WeChat Official Accounts platform](https://mp.weixin.qq.com/) to get an AppID

2. **Server address**
   - `VITE_SERVER_BASEURL`: Your server address, so that users do not have to enter it. If it is empty, the app opens its settings page before login. It also applies to WeChat Mini Program builds

3. **App information**
   - `VITE_APP_TITLE`: Change to your app name
   - Update icon assets such as `src/static/logo.png`

4. **Other configuration**
   - Check the app configuration in `manifest.config.ts`
   - Change the tabbar configuration in `src/layouts/fg-tabbar/tabbarList.ts` as needed

### Detailed instructions

The screenshots show HBuilderX and DCloud with a Chinese interface, so the Chinese labels are given in parentheses.

#### 1. Get a uni-app AppID
![Generate an AppID](../../docs/images/manager-mobile/generate-appid.png)
- Copy the generated AppID to the environment variable `VITE_UNI_APPID`

#### 2. Run locally
![Run locally](../../docs/images/manager-mobile/run-locally.png)

**Debugging the App locally:**
1. Import the `manager-mobile` directory with HBuilderX
2. Re-identify the project
3. Connect a phone or use an emulator for on-device debugging

**Fixing project identification problems:**
![Re-identify the project](../../docs/images/manager-mobile/re-identify-project.png)

If HBuilderX does not identify the project type correctly:
- Right-click the project root and choose "Re-identify project type" (`重新识别项目类型`)
- Make sure the project is identified as a "uni-app" project

### Routing and authentication
- The route interceptor plugin `routeInterceptor` is registered in `src/main.ts`.
- Blacklist interception: Only pages configured as requiring login are checked (from `getNeedLoginPages` in `@/utils`).
- Login check: Based on user information (`useUserStore` in `pinia`). Users who are not logged in are redirected to `VITE_LOGIN_URL`, with a parameter for returning to the original page.

### Network requests
- Based on `alova` + `@alova/adapter-uniapp`, with the instance created in `src/http/request/alova.ts`.
- `baseURL` is read from the environment configuration (`getEnvBaseUrl`), and the domain can be switched dynamically through `method.config.meta.domain`.
- Authentication: By default, the `Authorization` header is injected from the local `token` (`uni.getStorageSync('token')`). If it is missing, the user is redirected to log in.
- Responses: HTTP errors with `statusCode !== 200` and business errors with `code !== 0` are handled uniformly. A `401` clears the token and redirects to login.

### Building and releasing

**WeChat Mini Program:**
1. Make sure the correct `VITE_WX_APPID` is configured
2. Run `pnpm build:mp`. The output is in `dist/build/mp-weixin`
3. Import the project directory with WeChat DevTools and upload the code
4. Submit it for review on the WeChat Official Accounts platform

**Android & iOS App:**

#### 3. Package and release the App

**Step 1: Prepare for packaging**
![Release step 1](../../docs/images/manager-mobile/release-step-1.png)

1. Make sure the correct `VITE_UNI_APPID` is configured
2. Run `pnpm build:app`. The output is in `dist/build/app`
3. Import the project directory with HBuilderX
4. In HBuilderX, click "Release" (`发行`) → "Native App - Cloud Packaging" (`原生App-云打包`)

**Step 2: Configure the packaging parameters**
![Release step 2](../../docs/images/manager-mobile/release-step-2.png)

1. **App icon and splash screen**: Upload the app icon and splash screen image
2. **App version**: Set the version number and version name
3. **Signing certificate**:
   - Android: Upload the keystore certificate file
   - iOS: Configure the developer certificate and provisioning profile
4. **Package name**: Set the app's package name (Bundle ID)
5. **Package type**: Choose a test package or a release package
6. Click "Package" (`打包`) to start cloud packaging

**Publishing to app stores:**
- **Android**: Upload the generated APK file to the Android app stores
- **iOS**: Upload the generated IPA file to the App Store through App Store Connect (requires an Apple developer account)

### Conventions and tooling
- Pages and subpackages: Generated by `@uni-helper/vite-plugin-uni-pages` and `pages.config.ts`. The tabbar configuration is in `src/layouts/fg-tabbar/tabbarList.ts`.
- Automatic imports of components and hooks: See `unplugin-auto-import` and `@uni-helper/vite-plugin-uni-components` in `vite.config.ts`.
- Styles: Use UnoCSS and `src/style/index.scss`.
- State management: `pinia` + `pinia-plugin-persistedstate`.
- Code style: `eslint`, `husky`, and `lint-staged` are built in, with automatic formatting before commits (`lint-staged`).

### Common scripts
```bash
# Development
pnpm dev:mp        # Same as dev:mp-weixin

# Build
pnpm build:mp      # Same as build:mp-weixin

# Other
pnpm type-check
pnpm lint && pnpm lint:fix
```

### License
MIT
