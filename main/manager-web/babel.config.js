module.exports = {
  presets: [
    ['@vue/cli-plugin-babel/preset', {
      useBuiltIns: 'usage',
      corejs: 3
    }]
  ],
  plugins: [
    '@babel/plugin-syntax-dynamic-import',  // Make sure dynamic imports (Lazy Loading) are supported
    '@babel/plugin-transform-runtime'
  ]
}
