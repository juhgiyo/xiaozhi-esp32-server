<script setup lang="ts">
import { onHide, onLaunch, onShow } from '@dcloudio/uni-app'
import { onMounted, watch } from 'vue'
import { usePageAuth } from '@/hooks/usePageAuth'
import { t } from '@/i18n'
import { useConfigStore } from '@/store'
import { useLangStore } from '@/store/lang'
import { getEnvBaseUrl } from '@/utils'
import 'abortcontroller-polyfill/dist/abortcontroller-polyfill-only'

usePageAuth()

const configStore = useConfigStore()
const langStore = useLangStore()

onLaunch(() => {
  console.log('App Launch')
  // Without a server address, the login page asks for one
  if (!getEnvBaseUrl())
    return
  // Get the public configuration
  configStore.fetchPublicConfig().catch((error) => {
    console.error('Failed to get the public configuration:', error)
  })
})
onShow(() => {
  console.log('App Show')
  // Delay with setTimeout, so that the tabBar is initialized
  setTimeout(() => {
    updateTabBarText()
  }, 100)
})

// Update the tabBar text dynamically
function updateTabBarText() {
  try {
    // Set the text of the home tab
    uni.setTabBarItem({
      index: 0,
      text: t('tabBar.home'),
      success: () => {},
      fail: (err) => {
        console.log('Failed to set the text of the home tab:', err)
      },
    })

    // Set the text of the network setup tab
    uni.setTabBarItem({
      index: 1,
      text: t('tabBar.deviceConfig'),
      success: () => {},
      fail: (err) => {
        console.log('Failed to set the text of the network setup tab:', err)
      },
    })

    // Set the text of the system tab
    uni.setTabBarItem({
      index: 2,
      text: t('tabBar.settings'),
      success: () => {},
      fail: (err) => {
        console.log('Failed to set the text of the system tab:', err)
      },
    })
  }
  catch (error) {
    console.log('Error while updating the tabBar text:', error)
  }
}
// Listen for language changes
onMounted(() => {
  // Update the tabBar text automatically when the language changes
  watch(() => langStore.currentLang, () => {
    console.log('Language changed, updating the tabBar text')
    // Update the tabBar text right after the language changes
    updateTabBarText()
  })
})

onHide(() => {
  console.log('App Hide')
})
</script>

<style lang="scss">
swiper,
scroll-view {
  flex: 1;
  height: 100%;
  overflow: hidden;
}

image {
  width: 100%;
  height: 100%;
  vertical-align: middle;
}
</style>
