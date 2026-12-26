/**
 * State of the tabbar. storageSync keeps the right tabbar page when the browser is refreshed
 * A simple reactive state instead of a global pinia state
 */
export const tabbarStore = reactive({
  curIdx: uni.getStorageSync('app-tabbar-index') || 0,
  setCurIdx(idx: number) {
    this.curIdx = idx
    uni.setStorageSync('app-tabbar-index', idx)
  },
})
