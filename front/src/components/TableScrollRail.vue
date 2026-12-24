<template>
  <Transition name="scroll-rail-fade">
    <div
      v-if="isVisible"
      ref="railControlsRef"
      class="fixed right-1.5 z-30 flex flex-col items-center gap-1.5 select-none transition-[top,opacity] duration-300 ease-out"
      :class="isEngaged || isHoveringButtons ? 'opacity-100' : 'opacity-75 hover:opacity-100'"
      :style="{ top: `${Math.round(currentTop)}px` }"
      @mouseenter="onButtonsEnter"
      @mouseleave="onButtonsLeave"
    >
      <!-- Scroll to Top of Table -->
      <button
        type="button"
        class="w-[34px] h-[34px] rounded-full flex items-center justify-center border shadow-md backdrop-blur-md transition-all duration-200 cursor-pointer"
        :class="isAtTop
          ? 'bg-white/50 dark:bg-slate-900/50 border-slate-200/70 dark:border-slate-700/60 text-slate-300 dark:text-slate-600 hover:text-slate-600 dark:hover:text-slate-300 hover:bg-white/80 dark:hover:bg-slate-800/80'
          : 'bg-white/75 dark:bg-slate-900/75 border-slate-200/90 dark:border-slate-700/80 text-slate-600 dark:text-slate-300 hover:bg-blue-600 hover:text-white hover:border-blue-600 dark:hover:bg-blue-500 dark:hover:border-blue-500 hover:shadow-lg hover:scale-105 active:scale-95'"
        title="Прокрутить в начало списка"
        aria-label="Прокрутить таблицу в начало"
        @click="scrollToTop"
      >
        <i class="pi pi-arrow-up text-xs font-bold"></i>
      </button>

      <!-- Scroll to Center of Table -->
      <button
        type="button"
        class="w-[34px] h-[34px] rounded-full flex items-center justify-center border shadow-md backdrop-blur-md transition-all duration-200 cursor-pointer"
        :class="isAtMiddle
          ? 'bg-white/50 dark:bg-slate-900/50 border-slate-200/70 dark:border-slate-700/60 text-slate-300 dark:text-slate-600 hover:text-slate-600 dark:hover:text-slate-300 hover:bg-white/80 dark:hover:bg-slate-800/80'
          : 'bg-white/75 dark:bg-slate-900/75 border-slate-200/90 dark:border-slate-700/80 text-slate-600 dark:text-slate-300 hover:bg-blue-600 hover:text-white hover:border-blue-600 dark:hover:bg-blue-500 dark:hover:border-blue-500 hover:shadow-lg hover:scale-105 active:scale-95'"
        title="Прокрутить в середину списка"
        aria-label="Прокрутить таблицу в середину"
        @click="scrollToMiddle"
      >
        <svg
          class="w-[15px] h-[15px]"
          viewBox="0 0 24 24"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <path
            d="M7.5 7.2L12 2.7L16.5 7.2"
            stroke="currentColor"
            stroke-width="2.3"
            stroke-linecap="butt"
            stroke-linejoin="miter"
          />
          <circle cx="12" cy="12" r="2.35" fill="currentColor" />
          <path
            d="M7.5 16.8L12 21.3L16.5 16.8"
            stroke="currentColor"
            stroke-width="2.3"
            stroke-linecap="butt"
            stroke-linejoin="miter"
          />
        </svg>
      </button>

      <!-- Scroll to Bottom of Table -->
      <button
        type="button"
        class="w-[34px] h-[34px] rounded-full flex items-center justify-center border shadow-md backdrop-blur-md transition-all duration-200 cursor-pointer"
        :class="isAtBottom
          ? 'bg-white/50 dark:bg-slate-900/50 border-slate-200/70 dark:border-slate-700/60 text-slate-300 dark:text-slate-600 hover:text-slate-600 dark:hover:text-slate-300 hover:bg-white/80 dark:hover:bg-slate-800/80'
          : 'bg-white/75 dark:bg-slate-900/75 border-slate-200/90 dark:border-slate-700/80 text-slate-600 dark:text-slate-300 hover:bg-blue-600 hover:text-white hover:border-blue-600 dark:hover:bg-blue-500 dark:hover:border-blue-500 hover:shadow-lg hover:scale-105 active:scale-95'"
        title="Прокрутить в конец списка"
        aria-label="Прокрутить таблицу в конец"
        @click="scrollToBottom"
      >
        <i class="pi pi-arrow-down text-xs font-bold"></i>
      </button>
    </div>
  </Transition>
</template>

<script setup>
import { ref, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

// Layout & ergonomic tuning constants
const GROUP_HEIGHT = 114 // 3 * 34px buttons + 2 * 6px gaps
const STRIP_WIDTH = 58 // Right-edge hover zone width (matches pr-10/pr-12 margin + slight lead-in)
const QUICK_TOOLS_SAFE_BOTTOM = 136 // Keep cleanly below QuickToolsWidget trigger tab
const DEADZONE_RADIUS = 66 // Freeze movement when cursor is near the 3 buttons so clicking is effortless
const FOLLOW_SETTLE_DELAY_MS = 140 // Short settle delay after moving inside the right strip
const FOLLOW_MAX_WAIT_MS = 230 // Smoothly keep up while gliding vertically along the strip
const RETURN_TO_BOTTOM_DELAY_MS = 650 // Grace period before gliding back to bottom-right resting spot
const POST_CLICK_LOCK_MS = 450 // Keep position steady right after a click

const railControlsRef = ref(null)
const isVisible = ref(false)
const isEngaged = ref(false)
const isHoveringButtons = ref(false)
const isAtTop = ref(true)
const isAtMiddle = ref(false)
const isAtBottom = ref(false)

const minY = ref(180)
const maxY = ref(500)
const currentTop = ref(500)

let activeMode = null // 'element' | 'window' | null
let activeTableEl = null
let activeScrollerEl = null

let followTimer = null
let followMaxTimer = null
let returnTimer = null
let pendingTargetTop = null
let clickLockUntil = 0

let mutationObserver = null
let resizeObserver = null
let recheckTimer = null
let routeRetryTimers = []

const clamp = (val, min, max) => Math.max(min, Math.min(max, val))

const clearFollowTimers = () => {
  if (followTimer) {
    clearTimeout(followTimer)
    followTimer = null
  }
  if (followMaxTimer) {
    clearTimeout(followMaxTimer)
    followMaxTimer = null
  }
  pendingTargetTop = null
}

const clearReturnTimer = () => {
  if (returnTimer) {
    clearTimeout(returnTimer)
    returnTimer = null
  }
}

const clearRouteRetryTimers = () => {
  routeRetryTimers.forEach((t) => clearTimeout(t))
  routeRetryTimers = []
}

const updateScrollEdgeFlags = () => {
  if (!isVisible.value || !activeMode) return
  if (activeMode === 'element' && activeScrollerEl) {
    const top = activeScrollerEl.scrollTop
    const maxScroll = Math.max(0, activeScrollerEl.scrollHeight - activeScrollerEl.clientHeight)
    const mid = maxScroll / 2
    const midTolerance = Math.max(24, maxScroll * 0.05)
    isAtTop.value = top <= 8
    isAtBottom.value = maxScroll - top <= 8
    isAtMiddle.value = !isAtTop.value && !isAtBottom.value && maxScroll > 40 && Math.abs(top - mid) <= midTolerance
  } else if (activeMode === 'window') {
    const docEl = document.scrollingElement || document.documentElement
    const top = window.scrollY || docEl.scrollTop || 0
    const maxScroll = Math.max(0, docEl.scrollHeight - window.innerHeight)
    const mid = maxScroll / 2
    const midTolerance = Math.max(24, maxScroll * 0.05)
    isAtTop.value = top <= 8
    isAtBottom.value = maxScroll - top <= 8
    isAtMiddle.value = !isAtTop.value && !isAtBottom.value && maxScroll > 40 && Math.abs(top - mid) <= midTolerance
  }
}

const detachScrollerListener = () => {
  if (activeScrollerEl) {
    activeScrollerEl.removeEventListener('scroll', onActiveScroll)
  }
  if (resizeObserver) {
    resizeObserver.disconnect()
  }
}

const onActiveScroll = () => {
  updateBoundsAndEdges()
}

const updateBoundsAndEdges = () => {
  if (!activeTableEl || !document.contains(activeTableEl)) {
    detectScrollContext()
    return
  }

  const rect = activeTableEl.getBoundingClientRect()
  const rawTop = Math.max(rect.top + 8, QUICK_TOOLS_SAFE_BOTTOM)
  const rawBottom = Math.min(rect.bottom, window.innerHeight - 10) - GROUP_HEIGHT - 6

  if (rawBottom < rawTop) {
    const fallback = clamp(rawTop, QUICK_TOOLS_SAFE_BOTTOM, Math.max(QUICK_TOOLS_SAFE_BOTTOM, window.innerHeight - GROUP_HEIGHT - 16))
    minY.value = fallback
    maxY.value = fallback
  } else {
    minY.value = rawTop
    maxY.value = rawBottom
  }

  if (!isEngaged.value && !isHoveringButtons.value) {
    currentTop.value = maxY.value
  } else {
    currentTop.value = clamp(currentTop.value, minY.value, maxY.value)
  }

  updateScrollEdgeFlags()
}

const findPrimaryTable = () => {
  const mainEl = document.querySelector('main')
  if (!mainEl) return null
  const tables = mainEl.querySelectorAll('.p-datatable')
  for (const tbl of tables) {
    // Skip hidden tables or any inside overlays/dialogs
    if (tbl.closest('.p-dialog, .p-drawer, .p-popover, [role="dialog"]')) continue
    const rect = tbl.getBoundingClientRect()
    if (rect.width > 0 && rect.height > 0) {
      return tbl
    }
  }
  return null
}

const detectScrollContext = () => {
  const tableEl = findPrimaryTable()
  if (!tableEl) {
    detachScrollerListener()
    activeTableEl = null
    activeScrollerEl = null
    activeMode = null
    isVisible.value = false
    isEngaged.value = false
    clearFollowTimers()
    clearReturnTimer()
    return
  }

  // Prefer internal PrimeVue scrollable container (e.g. CompanyListView desktop sticky table)
  const innerCandidates = [
    tableEl.querySelector('.p-datatable-table-container'),
    tableEl.querySelector('.p-datatable-wrapper'),
  ].filter(Boolean)

  let detectedMode = null
  let detectedScroller = null

  for (const el of innerCandidates) {
    const style = window.getComputedStyle(el)
    const overflowY = style.overflowY
    const canScrollY = overflowY === 'auto' || overflowY === 'scroll' || overflowY === 'overlay'
    if (canScrollY && el.scrollHeight > el.clientHeight + 24) {
      detectedMode = 'element'
      detectedScroller = el
      break
    }
  }

  // Fallback to window/document scroll (AnydeskListView, WebKassaView, ItsServicesView, DistributionsView, UsersView, mobile)
  if (!detectedMode) {
    const docEl = document.scrollingElement || document.documentElement
    if (docEl && docEl.scrollHeight > window.innerHeight + 24) {
      detectedMode = 'window'
      detectedScroller = null
    }
  }

  if (!detectedMode) {
    detachScrollerListener()
    activeTableEl = tableEl
    activeScrollerEl = null
    activeMode = null
    isVisible.value = false
    isEngaged.value = false
    clearFollowTimers()
    clearReturnTimer()
    if (resizeObserver) {
      resizeObserver.observe(tableEl)
      const tbody = tableEl.querySelector('tbody')
      if (tbody) resizeObserver.observe(tbody)
    }
    return
  }

  const scrollerChanged = activeMode !== detectedMode || activeScrollerEl !== detectedScroller || activeTableEl !== tableEl
  if (scrollerChanged) {
    detachScrollerListener()
    activeTableEl = tableEl
    activeMode = detectedMode
    activeScrollerEl = detectedScroller

    if (activeMode === 'element' && activeScrollerEl) {
      activeScrollerEl.addEventListener('scroll', onActiveScroll, { passive: true })
    }
    if (resizeObserver) {
      resizeObserver.observe(tableEl)
      if (activeScrollerEl) resizeObserver.observe(activeScrollerEl)
      const tbody = tableEl.querySelector('tbody')
      if (tbody) resizeObserver.observe(tbody)
    }
  }

  const wasVisible = isVisible.value
  isVisible.value = true
  updateBoundsAndEdges()
  if (!wasVisible) {
    currentTop.value = maxY.value
  }
}

const scheduleRecheck = () => {
  if (recheckTimer) clearTimeout(recheckTimer)
  recheckTimer = setTimeout(() => {
    recheckTimer = null
    detectScrollContext()
  }, 120)
}

const applyPendingFollow = () => {
  const target = pendingTargetTop
  clearFollowTimers()
  if (target === null || isHoveringButtons.value || Date.now() < clickLockUntil) return
  currentTop.value = clamp(target, minY.value, maxY.value)
}

const scheduleReturnToBottom = () => {
  if (returnTimer) return
  returnTimer = setTimeout(() => {
    returnTimer = null
    if (isHoveringButtons.value) return
    isEngaged.value = false
    currentTop.value = maxY.value
  }, RETURN_TO_BOTTOM_DELAY_MS)
}

const hasBlockingOverlay = () => {
  return Boolean(
    document.querySelector('[data-quick-tools-panel="true"]') ||
    document.querySelector('.p-dialog-mask, .p-drawer-mask')
  )
}

const handleWindowMouseMove = (e) => {
  if (!isVisible.value) return

  if (hasBlockingOverlay()) {
    clearFollowTimers()
    if (!isHoveringButtons.value) {
      scheduleReturnToBottom()
    }
    return
  }

  // Keep rock-solid while directly hovering buttons or right after clicking
  if (isHoveringButtons.value || Date.now() < clickLockUntil) {
    clearFollowTimers()
    clearReturnTimer()
    isEngaged.value = true
    return
  }

  const inStripX = e.clientX >= window.innerWidth - STRIP_WIDTH
  const inStripY = e.clientY >= minY.value - 18 && e.clientY <= maxY.value + GROUP_HEIGHT + 18

  if (inStripX && inStripY) {
    clearReturnTimer()
    isEngaged.value = true

    const currentCenterY = currentTop.value + GROUP_HEIGHT / 2
    const dist = Math.abs(e.clientY - currentCenterY)

    // Inside deadzone around buttons: freeze so user can effortlessly aim at Up or Down button
    if (dist <= DEADZONE_RADIUS) {
      clearFollowTimers()
      return
    }

    pendingTargetTop = clamp(e.clientY - GROUP_HEIGHT / 2, minY.value, maxY.value)

    if (followTimer) clearTimeout(followTimer)
    followTimer = setTimeout(applyPendingFollow, FOLLOW_SETTLE_DELAY_MS)

    if (!followMaxTimer) {
      followMaxTimer = setTimeout(applyPendingFollow, FOLLOW_MAX_WAIT_MS)
    }
  } else {
    clearFollowTimers()
    scheduleReturnToBottom()
  }
}

const handleDocumentMouseLeave = () => {
  if (!isVisible.value) return
  clearFollowTimers()
  isHoveringButtons.value = false
  scheduleReturnToBottom()
}

const onButtonsEnter = () => {
  isHoveringButtons.value = true
  isEngaged.value = true
  clearFollowTimers()
  clearReturnTimer()
}

const onButtonsLeave = () => {
  isHoveringButtons.value = false
  scheduleReturnToBottom()
}

const scrollToTop = () => {
  clickLockUntil = Date.now() + POST_CLICK_LOCK_MS
  clearFollowTimers()
  clearReturnTimer()

  if (activeMode === 'element' && activeScrollerEl) {
    activeScrollerEl.scrollTo({ top: 0, behavior: 'smooth' })
  } else if (activeMode === 'window') {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

const scrollToMiddle = () => {
  clickLockUntil = Date.now() + POST_CLICK_LOCK_MS
  clearFollowTimers()
  clearReturnTimer()

  if (activeMode === 'element' && activeScrollerEl) {
    const maxScroll = Math.max(0, activeScrollerEl.scrollHeight - activeScrollerEl.clientHeight)
    activeScrollerEl.scrollTo({ top: Math.round(maxScroll / 2), behavior: 'smooth' })
  } else if (activeMode === 'window') {
    const docEl = document.scrollingElement || document.documentElement
    const maxScroll = Math.max(0, Math.max(docEl.scrollHeight, document.body.scrollHeight) - window.innerHeight)
    window.scrollTo({ top: Math.round(maxScroll / 2), behavior: 'smooth' })
  }
}

const scrollToBottom = () => {
  clickLockUntil = Date.now() + POST_CLICK_LOCK_MS
  clearFollowTimers()
  clearReturnTimer()

  if (activeMode === 'element' && activeScrollerEl) {
    activeScrollerEl.scrollTo({ top: activeScrollerEl.scrollHeight, behavior: 'smooth' })
  } else if (activeMode === 'window') {
    const docEl = document.scrollingElement || document.documentElement
    const bottomY = Math.max(docEl.scrollHeight, document.body.scrollHeight)
    window.scrollTo({ top: bottomY, behavior: 'smooth' })
  }
}

const handleWindowScrollOrResize = () => {
  if (!isVisible.value) {
    scheduleRecheck()
    return
  }
  updateBoundsAndEdges()
}

watch(
  () => route.path,
  async () => {
    clearFollowTimers()
    clearReturnTimer()
    clearRouteRetryTimers()
    isEngaged.value = false
    isHoveringButtons.value = false
    await nextTick()
    detectScrollContext()
    // Re-check once async view data finishes rendering rows
    routeRetryTimers.push(setTimeout(detectScrollContext, 150))
    routeRetryTimers.push(setTimeout(detectScrollContext, 500))
  }
)

onMounted(() => {
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      scheduleRecheck()
    })
  }

  mutationObserver = new MutationObserver(() => {
    scheduleRecheck()
  })
  mutationObserver.observe(document.body, {
    childList: true,
    subtree: true,
  })

  window.addEventListener('mousemove', handleWindowMouseMove, { passive: true })
  window.addEventListener('scroll', handleWindowScrollOrResize, { passive: true })
  window.addEventListener('resize', handleWindowScrollOrResize, { passive: true })
  document.addEventListener('mouseleave', handleDocumentMouseLeave)

  nextTick(() => {
    detectScrollContext()
    routeRetryTimers.push(setTimeout(detectScrollContext, 200))
    routeRetryTimers.push(setTimeout(detectScrollContext, 600))
  })
})

onUnmounted(() => {
  clearFollowTimers()
  clearReturnTimer()
  clearRouteRetryTimers()
  if (recheckTimer) clearTimeout(recheckTimer)
  detachScrollerListener()
  if (mutationObserver) mutationObserver.disconnect()
  window.removeEventListener('mousemove', handleWindowMouseMove)
  window.removeEventListener('scroll', handleWindowScrollOrResize)
  window.removeEventListener('resize', handleWindowScrollOrResize)
  document.removeEventListener('mouseleave', handleDocumentMouseLeave)
})
</script>

<style scoped>
.scroll-rail-fade-enter-active,
.scroll-rail-fade-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.scroll-rail-fade-enter-from,
.scroll-rail-fade-leave-to {
  opacity: 0;
  transform: translateX(12px);
}
</style>
