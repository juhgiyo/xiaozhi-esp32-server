// # `pnpm upgrade` updates the `uniapp` dependencies
// # The upgrade also adds many unused dependencies, which should be removed to keep the package small
// # Just run the command below

const { exec } = require('node:child_process')

// The command to run
const dependencies = [
  '@dcloudio/uni-app-harmony',
  // TODO: delete or comment out the mini program platforms you do not need
  '@dcloudio/uni-mp-alipay',
  '@dcloudio/uni-mp-baidu',
  '@dcloudio/uni-mp-jd',
  '@dcloudio/uni-mp-kuaishou',
  '@dcloudio/uni-mp-lark',
  '@dcloudio/uni-mp-qq',
  '@dcloudio/uni-mp-toutiao',
  '@dcloudio/uni-mp-xhs',
  '@dcloudio/uni-quickapp-webview',
  // Comment out the following for the i18n template
  'vue-i18n',
]

// Run the command with exec
exec(`pnpm un ${dependencies.join(' ')}`, (error, stdout, stderr) => {
  if (error) {
    // Print the error, if there is one
    console.error(`Failed to run: ${error}`)
    return
  }
  // Print the normal output
  console.log(`stdout: ${stdout}`)
  // Also print the error output, if there is any
  console.error(`stderr: ${stderr}`)
})
