<template>
  <div
    ref="widgetRootRef"
    class="fixed right-0 top-14 z-50 flex items-start"
    @mouseenter="onWidgetEnter"
    @mouseleave="onWidgetLeave"
  >
    <!-- Floating Right Arrow Trigger (gently nudges periodically; opens curtain on hover or click) -->
    <button
      v-show="!panelOpen"
      type="button"
      class="mt-2 flex flex-col items-center justify-center gap-1.5 w-8 py-3 rounded-l-xl bg-white/50 dark:bg-slate-900/50 text-slate-400 dark:text-slate-500 hover:text-blue-600 dark:hover:text-blue-400 hover:w-9 border border-r-0 border-slate-200/60 dark:border-slate-700/50 shadow-lg backdrop-blur-lg transition-all cursor-pointer quick-arrow-nudge group"
      title="Быстрый AnyDesk, генератор паролей и статус агента"
      aria-label="Открыть панель быстрого AnyDesk и инструментов"
      @click="openPanel({ focusInput: true })"
    >
      <span
        class="w-2 h-2 rounded-full transition-colors duration-200"
        :class="companionStore.isOnline
          ? 'bg-slate-400 dark:bg-slate-500 group-hover:bg-emerald-500 group-hover:shadow-[0_0_6px_rgba(16,185,129,0.7)]'
          : 'bg-slate-300 dark:bg-slate-600'"
        :title="companionStore.isOnline ? 'Агент активен' : 'Агент офлайн'"
      ></span>
      <i class="pi pi-chevron-left text-xs font-bold group-hover:-translate-x-0.5 transition-all"></i>
      <i class="pi pi-desktop text-[10px] text-slate-400 dark:text-slate-500 group-hover:text-rose-500 dark:group-hover:text-rose-400 transition-colors duration-200"></i>
    </button>

    <!-- Semi-Transparent Right Overlay Curtain -->
    <Transition name="quick-panel-slide">
      <div
        v-if="panelOpen"
        class="w-[370px] max-w-[calc(100vw-1rem)] bg-white/50 dark:bg-slate-900/50 backdrop-blur-lg rounded-l-2xl shadow-2xl border border-r-0 border-slate-200/60 dark:border-slate-700/50 overflow-hidden flex flex-col"
      >
        <!-- Top Row: Password Generator Icon, Agent Status & Close Button -->
        <div class="px-3.5 py-2.5 bg-white/25 dark:bg-slate-900/25 border-b border-slate-200/50 dark:border-slate-700/50 flex items-center justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <!-- Password Generator Trigger -->
            <button
              type="button"
              class="w-8 h-8 rounded-lg flex items-center justify-center bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-amber-600 dark:text-amber-400 hover:bg-amber-50 dark:hover:bg-amber-950/50 hover:border-amber-300 dark:hover:border-amber-700 transition cursor-pointer shrink-0 shadow-2xs"
              title="Генератор надёжных паролей"
              @click="showPassGen = true"
            >
              <i class="pi pi-key text-xs"></i>
            </button>

            <!-- Companion Agent Status Indicator -->
            <button
              type="button"
              class="flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-xs font-medium cursor-pointer border transition truncate"
              :class="companionStore.isOnline
                ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800 hover:bg-emerald-100 dark:hover:bg-emerald-900/60'
                : 'bg-white dark:bg-slate-900 text-slate-500 dark:text-slate-400 border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800'"
              title="Статус локального агента ksz-helper (нажмите для проверки)"
              @click="companionStore.checkStatus()"
            >
              <span
                class="w-2 h-2 rounded-full shrink-0"
                :class="companionStore.isOnline ? 'bg-emerald-500 animate-pulse' : 'bg-slate-400'"
              ></span>
              <span class="truncate">{{ companionStore.isOnline ? 'Агент активен' : 'Агент офлайн' }}</span>
              <i class="pi pi-refresh text-[9px] opacity-60 shrink-0"></i>
            </button>
          </div>

          <button
            type="button"
            class="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-200/70 dark:hover:bg-slate-700/70 transition cursor-pointer shrink-0"
            title="Скрыть панель (Esc)"
            @click="closePanel"
          >
            <i class="pi pi-times text-xs"></i>
          </button>
        </div>

        <!-- Quick AnyDesk Body -->
        <div class="p-3.5 flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
              <i class="pi pi-desktop text-rose-500 text-xs"></i>
              <span>Быстрый AnyDesk</span>
            </span>
            <span class="text-[10px] text-slate-400 dark:text-slate-500 font-mono">Enter — подключиться</span>
          </div>

          <!-- Input & Launch Button -->
          <div class="flex items-center gap-1.5">
            <div class="relative flex-1 min-w-0">
              <IconField iconPosition="right" class="w-full">
                <InputText
                  ref="quickAnydeskInputRef"
                  v-model="quickAnydeskId"
                  placeholder="Введите AnyDesk ID..."
                  class="w-full text-xs font-mono !pr-7"
                  autocomplete="off"
                  @focus="onQuickAnydeskFocus"
                  @blur="onQuickAnydeskBlur"
                  @input="onQuickAnydeskInput"
                  @keydown.down.stop.prevent="navigateHistory(1)"
                  @keydown.up.stop.prevent="navigateHistory(-1)"
                  @keydown.esc.stop.prevent="closePanel"
                  @keydown.tab="onQuickAnydeskTab"
                  @keydown.enter.stop.prevent="onQuickAnydeskEnter"
                />
                <InputIcon
                  v-if="!quickAnydeskId"
                  class="pi pi-arrow-down-left text-slate-400 dark:text-slate-500 text-[10px]"
                  title="Нажмите Enter для запуска"
                />
              </IconField>
              <button
                v-if="quickAnydeskId"
                type="button"
                class="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 dark:text-slate-500 hover:text-slate-600 dark:hover:text-slate-300 transition cursor-pointer p-0.5"
                title="Очистить"
                @click="clearQuickAnydesk"
              >
                <i class="pi pi-times text-[10px]"></i>
              </button>
            </div>

            <Button
              icon="pi pi-arrow-right"
              severity="danger"
              size="small"
              class="!px-2.5 !py-1.5 shrink-0"
              title="Выбрать профиль и подключиться (Enter)"
              :disabled="!quickAnydeskId.trim()"
              @click="onQuickAnydeskButtonClick"
            />
          </div>

          <!-- Matched Workstations & Recent History List -->
          <div
            v-if="dbStationSuggestions.length > 0 || filteredHistory.length > 0"
            class="rounded-xl border border-slate-200/60 dark:border-slate-700/60 bg-white/45 dark:bg-slate-950/40 overflow-hidden"
          >
            <!-- Matched Workstations from Company Database -->
            <div v-if="dbStationSuggestions.length > 0">
              <div class="px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border-b border-emerald-100 dark:border-emerald-800/60 flex items-center justify-between">
                <span class="flex items-center gap-1">
                  <i class="pi pi-building text-[10px]"></i>
                  Рабочие места из базы
                </span>
                <span class="text-[9px] font-mono text-emerald-600 dark:text-emerald-400">
                  {{ dbStationSuggestions.length }} шт.
                </span>
              </div>
              <div class="divide-y divide-emerald-100/60 dark:divide-emerald-950/40">
                <div
                  v-for="st in dbStationSuggestions"
                  :key="`st_${st.id}`"
                  class="px-2.5 py-1.5 flex items-center justify-between gap-2 cursor-pointer transition select-none hover:bg-emerald-50/80 dark:hover:bg-emerald-950/50 text-slate-800 dark:text-slate-200"
                  @mousedown.prevent="selectDbStation(st)"
                >
                  <div class="flex flex-col min-w-0">
                    <div class="flex items-center gap-1.5 font-mono text-xs font-bold text-slate-900 dark:text-slate-100">
                      <i class="pi pi-desktop text-[11px] text-emerald-600 dark:text-emerald-400"></i>
                      <span>{{ st.anydesk_id }}</span>
                      <span v-if="st.any_pass" class="text-[10px] text-emerald-600 dark:text-emerald-400 flex items-center" title="Пароль задан">
                        <i class="pi pi-key text-[9px]"></i>
                      </span>
                    </div>
                    <div class="text-[11px] text-slate-600 dark:text-slate-300 truncate">
                      <span class="font-semibold">{{ st.company_place_name || st.company_name }}</span>
                      <span v-if="st.description" class="text-slate-400 dark:text-slate-500"> — {{ st.description }}</span>
                    </div>
                  </div>
                  <Tag value="В базе" severity="success" class="!text-[9px] !px-1.5 !py-0 shrink-0" />
                </div>
              </div>
            </div>

            <!-- Recent Buffer Section -->
            <div v-if="filteredHistory.length > 0">
              <div
                class="px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 bg-slate-100/70 dark:bg-slate-800/70 border-b border-slate-200/70 dark:border-slate-700/60 flex items-center justify-between"
                :class="{ 'border-t': dbStationSuggestions.length > 0 }"
              >
                <span class="flex items-center gap-1">
                  <i class="pi pi-history text-[10px]"></i>
                  Недавние подключения (буфер)
                </span>
                <span class="text-[9px] font-mono text-slate-400">
                  {{ filteredHistory.length }} / {{ quickHistoryList.length }}
                </span>
              </div>
              <div class="max-h-60 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800/70">
                <div
                  v-for="(item, idx) in filteredHistory"
                  :key="item.id || item.anydesk_id"
                  :class="[
                    'px-2.5 py-1.5 flex items-center justify-between gap-2 cursor-pointer transition select-none',
                    highlightedHistoryIndex === idx
                      ? 'bg-blue-50 dark:bg-blue-950/60 text-blue-900 dark:text-blue-200'
                      : 'hover:bg-white dark:hover:bg-slate-800/60 text-slate-800 dark:text-slate-200'
                  ]"
                  @mousedown.prevent="selectHistoryItem(item)"
                >
                  <div class="flex flex-col min-w-0">
                    <div class="flex items-center gap-1.5 font-mono text-xs font-bold text-slate-900 dark:text-slate-100">
                      <i class="pi pi-desktop text-[11px] text-rose-500"></i>
                      <span>{{ item.anydesk_id }}</span>
                    </div>
                    <div v-if="item.company_name" class="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                      {{ item.company_name }}
                    </div>
                  </div>
                  <div class="flex items-center gap-1 shrink-0">
                    <span class="text-[9px] text-slate-400 dark:text-slate-500 font-mono">
                      {{ formatHistoryTime(item.updated_at) }}
                    </span>
                    <button
                      type="button"
                      class="p-1 rounded text-slate-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/50 transition cursor-pointer"
                      title="Удалить из буфера"
                      @mousedown.stop.prevent="deleteHistoryItem(item)"
                      @click.stop.prevent="deleteHistoryItem(item)"
                    >
                      <i class="pi pi-times text-[10px]"></i>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div v-else class="text-[11px] text-slate-400 dark:text-slate-500 text-center py-3">
            История подключений пуста. Введите ID и нажмите Enter.
          </div>
        </div>
      </div>
    </Transition>
  </div>

  <!-- Modals triggered from the floating panel -->
  <PasswordGeneratorModal v-model="showPassGen" />
  <AnydeskVersionSelectModal
    v-model="showQuickAnydeskModal"
    :station="quickAnydeskStation"
  />
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import Tag from 'primevue/tag'
import { useToast } from 'primevue/usetoast'
import { useCompanionStore } from '../stores/companion'
import { anydeskApi } from '../api/anydesk'
import { convertKazakhToDigits } from '../utils/keyboard'
import PasswordGeneratorModal from './PasswordGeneratorModal.vue'
import AnydeskVersionSelectModal from './AnydeskVersionSelectModal.vue'

const toast = useToast()
const companionStore = useCompanionStore()

const widgetRootRef = ref(null)
const quickAnydeskInputRef = ref(null)
const panelOpen = ref(false)
const showPassGen = ref(false)
const isHoveringWidget = ref(false)
const isInputFocused = ref(false)
let hoverOpenTimer = null
let hoverCloseTimer = null

const quickAnydeskId = ref('')
const showQuickAnydeskModal = ref(false)
const quickAnydeskStation = ref(null)

const quickHistoryList = ref([])
const dbStationSuggestions = ref([])
const highlightedHistoryIndex = ref(-1)
let stationSearchTimeout = null

const clearHoverTimers = () => {
  if (hoverOpenTimer) {
    clearTimeout(hoverOpenTimer)
    hoverOpenTimer = null
  }
  if (hoverCloseTimer) {
    clearTimeout(hoverCloseTimer)
    hoverCloseTimer = null
  }
}

const openPanel = async ({ focusInput = false } = {}) => {
  clearHoverTimers()
  panelOpen.value = true
  if (quickHistoryList.value.length === 0) {
    loadQuickHistory()
  }
  if (focusInput) {
    await nextTick()
    const el = quickAnydeskInputRef.value?.$el || quickAnydeskInputRef.value
    if (el && typeof el.focus === 'function') {
      el.focus()
    }
  }
}

const closePanel = () => {
  clearHoverTimers()
  panelOpen.value = false
  isInputFocused.value = false
  highlightedHistoryIndex.value = -1
}

const scheduleAutoClose = (delay = 220) => {
  clearHoverTimers()
  hoverCloseTimer = setTimeout(() => {
    if (!isHoveringWidget.value && !isInputFocused.value && !showPassGen.value && !showQuickAnydeskModal.value) {
      closePanel()
    }
  }, delay)
}

const onWidgetEnter = () => {
  isHoveringWidget.value = true
  clearHoverTimers()
  if (!panelOpen.value) {
    hoverOpenTimer = setTimeout(() => {
      if (isHoveringWidget.value && !panelOpen.value) {
        openPanel({ focusInput: false })
      }
    }, 250)
  }
}

const onWidgetLeave = () => {
  isHoveringWidget.value = false
  clearHoverTimers()
  if (panelOpen.value) {
    scheduleAutoClose(220)
  }
}

const copyToClipboard = async (text) => {
  if (!text) return false
  try {
    if (navigator?.clipboard?.writeText) {
      await navigator.clipboard.writeText(text)
      return true
    }
  } catch (e) {}
  try {
    const textArea = document.createElement('textarea')
    textArea.value = text
    document.body.appendChild(textArea)
    textArea.select()
    document.execCommand('copy')
    document.body.removeChild(textArea)
    return true
  } catch (e) {
    return false
  }
}

const loadQuickHistory = async () => {
  try {
    const res = await anydeskApi.getQuickHistory({ limit: 500 })
    quickHistoryList.value = res.data?.results || res.data || []
  } catch (e) {
    console.error('Failed to load quick anydesk history:', e)
  }
}

const searchDbStations = (query) => {
  clearTimeout(stationSearchTimeout)
  const converted = convertKazakhToDigits(query)
  const clean = converted.replace(/\s+/g, '').trim()
  if (!clean || clean.length < 2) {
    dbStationSuggestions.value = []
    return
  }
  stationSearchTimeout = setTimeout(async () => {
    try {
      const res = await anydeskApi.getAnydeskStations({ search: clean, page_size: 5 })
      const list = res.data?.results || res.data || []
      dbStationSuggestions.value = list.slice(0, 5)
    } catch (e) {
      dbStationSuggestions.value = []
    }
  }, 250)
}

const filteredHistory = computed(() => {
  const convertedQ = convertKazakhToDigits(quickAnydeskId.value)
  const q = convertedQ.trim()
  if (!q) {
    return quickHistoryList.value.slice(0, 20)
  }
  const cleanQ = q.replace(/\s+/g, '').toLowerCase()
  const qLower = q.toLowerCase()
  return quickHistoryList.value
    .filter((item) => {
      const cleanId = String(item.anydesk_id || '').replace(/\s+/g, '').toLowerCase()
      const compName = String(item.company_name || '').toLowerCase()
      return cleanId.includes(cleanQ) || compName.includes(qLower)
    })
    .slice(0, 20)
})

const onQuickAnydeskFocus = () => {
  isInputFocused.value = true
  clearHoverTimers()
  if (quickHistoryList.value.length === 0) {
    loadQuickHistory()
  }
  highlightedHistoryIndex.value = -1
  if (quickAnydeskId.value.trim().length >= 2) {
    searchDbStations(quickAnydeskId.value)
  }
}

const onQuickAnydeskBlur = () => {
  isInputFocused.value = false
  if (!isHoveringWidget.value) {
    scheduleAutoClose(220)
  }
}

const onQuickAnydeskInput = () => {
  quickAnydeskId.value = convertKazakhToDigits(quickAnydeskId.value)
  highlightedHistoryIndex.value = -1
  searchDbStations(quickAnydeskId.value)
}

const clearQuickAnydesk = () => {
  quickAnydeskId.value = ''
  dbStationSuggestions.value = []
  highlightedHistoryIndex.value = -1
}

const navigateHistory = (direction) => {
  const len = filteredHistory.value.length
  if (len === 0) return
  let next = highlightedHistoryIndex.value + direction
  if (next < 0) next = len - 1
  if (next >= len) next = 0
  highlightedHistoryIndex.value = next
}

const onQuickAnydeskTab = (e) => {
  if (dbStationSuggestions.value.length > 0) {
    e.preventDefault()
    quickAnydeskId.value = dbStationSuggestions.value[0].anydesk_id
    return
  }
  if (filteredHistory.value.length > 0) {
    e.preventDefault()
    const item = highlightedHistoryIndex.value >= 0
      ? filteredHistory.value[highlightedHistoryIndex.value]
      : filteredHistory.value[0]
    if (item) {
      quickAnydeskId.value = item.anydesk_id
    }
  }
}

const selectDbStation = async (station) => {
  quickAnydeskId.value = station.anydesk_id
  await launchQuickAnydesk()
}

const selectHistoryItem = async (item) => {
  quickAnydeskId.value = item.anydesk_id
  await launchQuickAnydesk()
}

const deleteHistoryItem = async (item) => {
  try {
    if (item.id) {
      await anydeskApi.deleteQuickHistory(item.id)
    }
    const idx = quickHistoryList.value.findIndex(
      (h) => (item.id && h.id === item.id) || h.anydesk_id === item.anydesk_id
    )
    if (idx !== -1) {
      quickHistoryList.value.splice(idx, 1)
    }
    toast.add({
      severity: 'info',
      summary: 'Буфер AnyDesk',
      detail: `Номер ${item.anydesk_id} удален из истории`,
      life: 2000,
    })
  } catch (e) {
    console.error('Failed to delete history item:', e)
  }
}

const formatHistoryTime = (dateStr) => {
  if (!dateStr) return ''
  try {
    const d = new Date(dateStr)
    const now = new Date()
    const isToday = d.toDateString() === now.toDateString()
    const hours = String(d.getHours()).padStart(2, '0')
    const mins = String(d.getMinutes()).padStart(2, '0')
    if (isToday) {
      return `${hours}:${mins}`
    }
    const day = String(d.getDate()).padStart(2, '0')
    const month = String(d.getMonth() + 1).padStart(2, '0')
    return `${day}.${month}`
  } catch (e) {
    return ''
  }
}

const onQuickAnydeskEnter = async () => {
  quickAnydeskId.value = convertKazakhToDigits(quickAnydeskId.value)
  if (highlightedHistoryIndex.value >= 0 && filteredHistory.value[highlightedHistoryIndex.value]) {
    const item = filteredHistory.value[highlightedHistoryIndex.value]
    await selectHistoryItem(item)
    return
  }
  await launchQuickAnydesk()
}

const onQuickAnydeskButtonClick = async () => {
  await launchQuickAnydesk()
}

const launchQuickAnydesk = async () => {
  const converted = convertKazakhToDigits(quickAnydeskId.value)
  const rawId = converted.trim()
  const cleanId = rawId.replace(/\s+/g, '')
  quickAnydeskId.value = cleanId

  if (!cleanId) {
    toast.add({
      severity: 'warn',
      summary: 'AnyDesk ID',
      detail: 'Введите AnyDesk ID для подключения',
      life: 2500,
    })
    return
  }

  const cleanDigits = cleanId.replace(/\D/g, '')
  let matchedStation = null

  if (cleanDigits) {
    try {
      const res = await anydeskApi.getAnydeskStations({ search: cleanId })
      const results = res.data?.results || res.data || []
      matchedStation = results.find(
        (s) => s.anydesk_id && s.anydesk_id.replace(/\D/g, '') === cleanDigits
      )
    } catch (e) {}
  }

  if (matchedStation) {
    const placeName = matchedStation.company_place_name || matchedStation.company_name || 'Заведение'
    const stationDesc = matchedStation.description || 'Рабочее место'
    quickAnydeskStation.value = {
      anydesk_id: matchedStation.anydesk_id,
      description: `${placeName} (${stationDesc})`,
      any_pass: matchedStation.any_pass || '',
    }

    let passCopied = false
    if (matchedStation.any_pass) {
      passCopied = await copyToClipboard(matchedStation.any_pass)
    }

    toast.add({
      severity: passCopied ? 'success' : 'info',
      summary: placeName,
      detail: passCopied
        ? `Рабочее место: «${stationDesc}» • Пароль скопирован в буфер`
        : `Рабочее место: «${stationDesc}»`,
      life: 4000,
    })
  } else {
    quickAnydeskStation.value = {
      anydesk_id: cleanId,
      description: 'Быстрое подключение',
      any_pass: '',
    }
  }

  try {
    const compName = matchedStation
      ? ((matchedStation.company_place_name || matchedStation.company_name)
          ? `${matchedStation.company_place_name || matchedStation.company_name} (${matchedStation.description || 'Рабочее место'})`
          : (matchedStation.description || ''))
      : ''
    const saveRes = await anydeskApi.saveQuickHistory({
      anydesk_id: cleanId,
      company_name: compName,
    })
    if (saveRes.data) {
      const savedItem = saveRes.data
      const idx = quickHistoryList.value.findIndex((h) => h.anydesk_id === cleanId)
      if (idx !== -1) {
        quickHistoryList.value.splice(idx, 1)
      }
      quickHistoryList.value.unshift(savedItem)
      if (quickHistoryList.value.length > 500) {
        quickHistoryList.value.splice(500)
      }
    }
  } catch (err) {
    console.error('Error saving quick anydesk history:', err)
  }

  showQuickAnydeskModal.value = true
}

const handleClickOutside = (e) => {
  if (!panelOpen.value) return
  // Do not close while a modal dialog (password generator or AnyDesk version select) is open
  if (showPassGen.value || showQuickAnydeskModal.value) return
  if (widgetRootRef.value && !widgetRootRef.value.contains(e.target)) {
    closePanel()
  }
}

const handleKeydown = (e) => {
  if (e.key === 'Escape' && panelOpen.value && !showPassGen.value && !showQuickAnydeskModal.value) {
    closePanel()
  }
}

watch([showPassGen, showQuickAnydeskModal], ([passOpen, adOpen]) => {
  if (!passOpen && !adOpen && panelOpen.value && !isHoveringWidget.value && !isInputFocused.value) {
    scheduleAutoClose(200)
  }
})

onMounted(() => {
  window.addEventListener('click', handleClickOutside)
  window.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  clearHoverTimers()
  window.removeEventListener('click', handleClickOutside)
  window.removeEventListener('keydown', handleKeydown)
  clearTimeout(stationSearchTimeout)
})
</script>

<style scoped>
@keyframes quickArrowNudge {
  0%, 78%, 100% {
    transform: translateX(0);
  }
  84% {
    transform: translateX(-5px);
  }
  89% {
    transform: translateX(0);
  }
  94% {
    transform: translateX(-3px);
  }
}

.quick-arrow-nudge {
  animation: quickArrowNudge 6.5s ease-in-out infinite;
}

.quick-arrow-nudge:hover {
  animation: none;
}

.quick-panel-slide-enter-active,
.quick-panel-slide-leave-active {
  transition: opacity 0.2s ease, transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
}

.quick-panel-slide-enter-from,
.quick-panel-slide-leave-to {
  opacity: 0;
  transform: translateX(24px) scale(0.98);
}
</style>
