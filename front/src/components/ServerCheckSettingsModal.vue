<template>
  <Dialog
    v-model:visible="visible"
    modal
    dismissableMask
    :style="{ width: '680px', maxWidth: '96vw' }"
    :closable="true"
  >
    <template #header>
      <div class="flex items-center gap-2.5">
        <div class="w-9 h-9 rounded-xl bg-blue-100 dark:bg-blue-950/70 text-blue-700 dark:text-blue-300 flex items-center justify-center shrink-0">
          <i class="pi pi-cog text-base" :class="configState.is_running ? 'pi-spin' : ''"></i>
        </div>
        <div>
          <h3 class="text-base font-bold text-slate-900 dark:text-slate-100 m-0 leading-tight">
            Настройки проверки состояния серверов
          </h3>
          <p class="text-xs text-slate-500 dark:text-slate-400 m-0 mt-0.5">
            Расписание: ежедневно в <strong>{{ scheduleTimesLabel }}</strong> • таймаут {{ configState.timeout_seconds || 3 }} сек на сервер (10 потоков)
          </p>
        </div>
      </div>
    </template>

    <div v-if="loading" class="flex justify-center items-center py-14 text-slate-400">
      <i class="pi pi-spin pi-spinner text-2xl"></i>
    </div>

    <div v-else class="flex flex-col gap-4 text-xs py-1">
      <!-- Schedule Toggle, Editable Times & Last Run Info -->
      <div class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex flex-col gap-2.5">
        <div class="flex items-center justify-between gap-3 flex-wrap">
          <label class="inline-flex items-center gap-2 cursor-pointer select-none font-semibold text-slate-800 dark:text-slate-100">
            <Checkbox v-model="scheduleEnabled" :binary="true" inputId="srv_sched_enabled" />
            <span>Автоматическая проверка по расписанию</span>
          </label>
          <span
            class="inline-flex items-center gap-1.5 text-[11px] font-semibold px-2 py-0.5 rounded-full border"
            :class="scheduleEnabled
              ? 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800'
              : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border-slate-300 dark:border-slate-700'"
          >
            <i :class="scheduleEnabled ? 'pi pi-clock' : 'pi pi-pause-circle'" class="text-[10px]"></i>
            {{ scheduleEnabled ? 'Активно' : 'Приостановлено' }}
          </span>
        </div>

        <!-- Editable Schedule Time Slots -->
        <div class="flex items-center gap-2 flex-wrap">
          <span class="text-[11px] font-semibold text-slate-500 dark:text-slate-400">Время запуска:</span>
          <div
            v-for="(t, idx) in scheduleTimes"
            :key="idx"
            class="inline-flex items-center gap-1 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-lg px-2 py-1"
            :class="!scheduleEnabled ? 'opacity-50' : ''"
          >
            <input
              type="time"
              :value="t"
              :disabled="!scheduleEnabled"
              class="bg-transparent text-xs font-mono font-bold text-slate-800 dark:text-slate-100 outline-none cursor-pointer"
              @input="updateScheduleTime(idx, $event.target.value)"
            />
            <button
              v-if="scheduleTimes.length > 1"
              type="button"
              :disabled="!scheduleEnabled"
              class="text-slate-400 hover:text-rose-500 transition cursor-pointer disabled:cursor-not-allowed"
              title="Удалить время"
              @click="removeScheduleTime(idx)"
            >
              <i class="pi pi-times text-[10px]"></i>
            </button>
          </div>

          <button
            v-if="scheduleTimes.length < 6"
            type="button"
            :disabled="!scheduleEnabled"
            class="inline-flex items-center gap-1 px-2 py-1 rounded-lg border border-dashed border-slate-300 dark:border-slate-600 text-[11px] font-semibold text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-950/40 transition cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
            @click="addScheduleTime"
          >
            <i class="pi pi-plus text-[10px]"></i>
            <span>Добавить время</span>
          </button>
        </div>

        <div v-if="configState.last_run_started_at" class="text-[11px] text-slate-500 dark:text-slate-400 flex flex-wrap items-center gap-x-3 gap-y-1 pt-1 border-t border-slate-200/70 dark:border-slate-700/70">
          <span>
            Последний запуск:
            <strong class="text-slate-700 dark:text-slate-200">{{ formatDateTime(configState.last_run_started_at) }}</strong>
            <span v-if="configState.last_run_trigger">
              ({{ configState.last_run_trigger === 'scheduled' ? 'по расписанию' : 'вручную' }})
            </span>
          </span>
          <span v-if="!configState.is_running && configState.total_targets > 0" class="font-mono">
            <span class="text-emerald-600 dark:text-emerald-400 font-semibold">● {{ configState.online_count }}</span>
            <span class="mx-1 text-slate-400">/</span>
            <span class="text-rose-600 dark:text-rose-400 font-semibold">● {{ configState.offline_count }}</span>
            <span class="ml-1 text-slate-400">(из {{ configState.total_targets }})</span>
          </span>
        </div>
      </div>

      <!-- Live Batch Progress Banner -->
      <div
        v-if="configState.is_running"
        class="p-3 rounded-xl bg-blue-50/80 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 flex flex-col gap-2"
      >
        <div class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2 font-semibold text-blue-900 dark:text-blue-200">
            <i class="pi pi-spin pi-spinner text-blue-600 dark:text-blue-400"></i>
            <span>Выполняется проверка серверов: {{ configState.checked_count }} из {{ configState.total_targets }}</span>
          </div>
          <div class="flex items-center gap-2 font-mono text-[11px]">
            <span class="text-emerald-700 dark:text-emerald-400 font-bold">● {{ configState.online_count }}</span>
            <span class="text-rose-700 dark:text-rose-400 font-bold">● {{ configState.offline_count }}</span>
          </div>
        </div>
        <ProgressBar :value="progressPercent" style="height: 6px;" :showValue="false" />
      </div>

      <!-- Filter Grid -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <!-- 1. Departments -->
        <div class="p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 flex flex-col gap-2">
          <div class="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-1.5">
            <span class="font-bold text-slate-700 dark:text-slate-200 uppercase tracking-wide text-[11px]">
              Департаменты
            </span>
            <label class="inline-flex items-center gap-1.5 cursor-pointer select-none text-[11px] text-blue-600 dark:text-blue-400 font-semibold">
              <Checkbox
                :binary="true"
                :modelValue="isAllDeptsSelected"
                :indeterminate="isDeptsIndeterminate"
                @change="toggleAllDepts"
              />
              <span>Все ({{ selectedDepartments.length }}/{{ allDepartments.length }})</span>
            </label>
          </div>
          <div class="flex flex-col gap-1 max-h-36 overflow-y-auto pr-1">
            <label
              v-for="dept in allDepartments"
              :key="dept"
              class="flex items-center gap-2 p-1 rounded hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer select-none"
            >
              <Checkbox v-model="selectedDepartments" :value="dept" @change="onFiltersEdited" />
              <span class="text-slate-800 dark:text-slate-200 font-medium">{{ dept }}</span>
            </label>
          </div>
        </div>

        <!-- 2. Company Active / Inactive Status -->
        <div class="p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 flex flex-col gap-2">
          <div class="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-1.5">
            <span class="font-bold text-slate-700 dark:text-slate-200 uppercase tracking-wide text-[11px]">
              Статус заведения
            </span>
            <label class="inline-flex items-center gap-1.5 cursor-pointer select-none text-[11px] text-blue-600 dark:text-blue-400 font-semibold">
              <Checkbox
                :binary="true"
                :modelValue="selectedStatuses.length === 2"
                :indeterminate="selectedStatuses.length === 1"
                @change="toggleAllStatuses"
              />
              <span>Все</span>
            </label>
          </div>
          <div class="flex flex-col gap-1.5">
            <label class="flex items-center gap-2 p-1.5 rounded hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer select-none">
              <Checkbox v-model="selectedStatuses" value="active" @change="onFiltersEdited" />
              <span class="w-2 h-2 rounded-full bg-emerald-500"></span>
              <span class="text-slate-800 dark:text-slate-200 font-medium">Активные</span>
            </label>
            <label class="flex items-center gap-2 p-1.5 rounded hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer select-none">
              <Checkbox v-model="selectedStatuses" value="inactive" @change="onFiltersEdited" />
              <span class="w-2 h-2 rounded-full bg-rose-500"></span>
              <span class="text-slate-800 dark:text-slate-200 font-medium">Неактивные</span>
            </label>
          </div>
        </div>

        <!-- 3. License Status -->
        <div class="p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 flex flex-col gap-2">
          <div class="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-1.5">
            <span class="font-bold text-slate-700 dark:text-slate-200 uppercase tracking-wide text-[11px]">
              Состояние лицензии
            </span>
            <label class="inline-flex items-center gap-1.5 cursor-pointer select-none text-[11px] text-blue-600 dark:text-blue-400 font-semibold">
              <Checkbox
                :binary="true"
                :modelValue="isAllLicenseStatusesSelected"
                :indeterminate="isLicenseStatusesIndeterminate"
                @change="toggleAllLicenseStatuses"
              />
              <span>Все ({{ selectedLicenseStatuses.length }}/{{ licenseStatusOptions.length }})</span>
            </label>
          </div>
          <div class="flex flex-col gap-1">
            <label
              v-for="st in licenseStatusOptions"
              :key="st.value"
              class="flex items-center gap-2 p-1 rounded hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer select-none"
            >
              <Checkbox v-model="selectedLicenseStatuses" :value="st.value" @change="onFiltersEdited" />
              <span class="w-2 h-2 rounded-full shrink-0" :class="st.dotClass"></span>
              <span class="text-slate-800 dark:text-slate-200 font-medium">{{ st.label }}</span>
            </label>
          </div>
        </div>

        <!-- 4. iiko Versions -->
        <div class="p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 flex flex-col gap-2">
          <div class="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-1.5">
            <span class="font-bold text-slate-700 dark:text-slate-200 uppercase tracking-wide text-[11px]">
              Версия iiko
            </span>
            <label class="inline-flex items-center gap-1.5 cursor-pointer select-none text-[11px] text-blue-600 dark:text-blue-400 font-semibold">
              <Checkbox
                :binary="true"
                :modelValue="isAllVersionsSelected"
                :indeterminate="isVersionsIndeterminate"
                @change="toggleAllVersions"
              />
              <span>Все ({{ selectedVersions.length }}/{{ allVersions.length }})</span>
            </label>
          </div>
          <InputText
            v-model="versionSearch"
            placeholder="Поиск версии..."
            class="w-full !text-xs !py-1"
          />
          <div class="flex flex-col gap-0.5 max-h-32 overflow-y-auto pr-1">
            <label
              v-for="ver in filteredVersions"
              :key="ver"
              class="flex items-center gap-2 p-1 rounded hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer select-none"
            >
              <Checkbox v-model="selectedVersions" :value="ver" @change="onFiltersEdited" />
              <span class="font-mono text-slate-800 dark:text-slate-200 font-medium">{{ ver }}</span>
            </label>
            <div v-if="!filteredVersions.length" class="text-center py-3 text-slate-400 text-[11px]">
              Версии не найдены
            </div>
          </div>
        </div>
      </div>

      <!-- Matching Count Summary -->
      <div class="px-3 py-2.5 rounded-xl bg-slate-100/80 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-2 flex-wrap">
        <div class="flex items-center gap-2 text-slate-700 dark:text-slate-200">
          <i class="pi pi-server text-blue-600 dark:text-blue-400"></i>
          <span>Под выбранные параметры попадает:</span>
          <strong class="font-mono text-sm text-slate-900 dark:text-white">
            <i v-if="countingPreview" class="pi pi-spin pi-spinner text-xs"></i>
            <span v-else>{{ previewCount }}</span>
          </strong>
          <span>заведений (с указанным сервером)</span>
        </div>
        <span v-if="hasUnsavedChanges" class="text-[11px] font-semibold text-amber-600 dark:text-amber-400">
          Есть несохранённые изменения
        </span>
      </div>
    </div>

    <template #footer>
      <div class="flex items-center justify-between gap-2 flex-wrap w-full">
        <Button
          label="Запустить проверку сейчас"
          icon="pi pi-play"
          severity="success"
          outlined
          size="small"
          :loading="startingRun || configState.is_running"
          :disabled="loading || saving || configState.is_running || previewCount === 0"
          @click="handleRunNow"
        />

        <div class="flex items-center gap-2">
          <Button
            label="Закрыть"
            severity="secondary"
            text
            size="small"
            @click="visible = false"
          />
          <Button
            label="Сохранить"
            icon="pi pi-check"
            severity="primary"
            size="small"
            :loading="saving"
            :disabled="loading"
            @click="handleSave"
          />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import Checkbox from 'primevue/checkbox'
import InputText from 'primevue/inputtext'
import ProgressBar from 'primevue/progressbar'
import { useToast } from 'primevue/usetoast'
import { companiesApi } from '../api/companies'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  departments: {
    type: Array,
    default: () => [],
  },
  versions: {
    type: Array,
    default: () => [],
  },
})

const emit = defineEmits(['update:modelValue', 'completed', 'running-change'])

const toast = useToast()

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const licenseStatusOptions = [
  { value: 'active', label: 'Действующая', dotClass: 'bg-emerald-500' },
  { value: 'error', label: 'С ошибками', dotClass: 'bg-red-500' },
  { value: 'expired', label: 'Просроченная', dotClass: 'bg-amber-500' },
  { value: 'not_requested', label: 'Не запрошенная', dotClass: 'bg-slate-400' },
]

const allDepartments = computed(() => {
  const list = props.departments || []
  return list.length ? list : ['Запад']
})

const allVersions = computed(() => props.versions || [])

const loading = ref(false)
const saving = ref(false)
const startingRun = ref(false)
const countingPreview = ref(false)
const hasUnsavedChanges = ref(false)

const scheduleEnabled = ref(true)
const scheduleTimes = ref(['06:00', '13:00'])
const selectedDepartments = ref([])
const selectedStatuses = ref(['active', 'inactive'])
const selectedLicenseStatuses = ref(licenseStatusOptions.map(o => o.value))
const selectedVersions = ref([])
const versionSearch = ref('')

const configState = ref({
  timeout_seconds: 3,
  is_running: false,
  last_run_started_at: null,
  last_run_finished_at: null,
  last_run_trigger: '',
  total_targets: 0,
  checked_count: 0,
  online_count: 0,
  offline_count: 0,
})
const previewCount = ref(0)

let pollTimer = null
let previewTimer = null

const filteredVersions = computed(() => {
  const q = versionSearch.value.trim().toLowerCase()
  if (!q) return allVersions.value
  return allVersions.value.filter(v => String(v).toLowerCase().includes(q))
})

const isAllDeptsSelected = computed(() =>
  allDepartments.value.length > 0 && allDepartments.value.every(d => selectedDepartments.value.includes(d))
)
const isDeptsIndeterminate = computed(() =>
  selectedDepartments.value.length > 0 && !isAllDeptsSelected.value
)

const isAllLicenseStatusesSelected = computed(() =>
  licenseStatusOptions.every(o => selectedLicenseStatuses.value.includes(o.value))
)
const isLicenseStatusesIndeterminate = computed(() =>
  selectedLicenseStatuses.value.length > 0 && !isAllLicenseStatusesSelected.value
)

const isAllVersionsSelected = computed(() =>
  allVersions.value.length > 0 && allVersions.value.every(v => selectedVersions.value.includes(v))
)
const isVersionsIndeterminate = computed(() =>
  selectedVersions.value.length > 0 && !isAllVersionsSelected.value
)

const progressPercent = computed(() => {
  const total = configState.value.total_targets || 0
  if (total <= 0) return 0
  return Math.min(100, Math.round(((configState.value.checked_count || 0) / total) * 100))
})

const toggleAllDepts = () => {
  selectedDepartments.value = isAllDeptsSelected.value ? [] : [...allDepartments.value]
  onFiltersEdited()
}

const toggleAllStatuses = () => {
  selectedStatuses.value = selectedStatuses.value.length === 2 ? [] : ['active', 'inactive']
  onFiltersEdited()
}

const toggleAllLicenseStatuses = () => {
  selectedLicenseStatuses.value = isAllLicenseStatusesSelected.value
    ? []
    : licenseStatusOptions.map(o => o.value)
  onFiltersEdited()
}

const toggleAllVersions = () => {
  selectedVersions.value = isAllVersionsSelected.value ? [] : [...allVersions.value]
  onFiltersEdited()
}

const scheduleTimesLabel = computed(() => {
  const valid = scheduleTimes.value.filter(t => /^\d{2}:\d{2}$/.test(String(t || '').trim()))
  return valid.length ? valid.join(', ') : '06:00, 13:00'
})

const updateScheduleTime = (idx, val) => {
  scheduleTimes.value[idx] = val
  hasUnsavedChanges.value = true
}

const addScheduleTime = () => {
  if (scheduleTimes.value.length >= 6) return
  scheduleTimes.value.push('18:00')
  hasUnsavedChanges.value = true
}

const removeScheduleTime = (idx) => {
  if (scheduleTimes.value.length <= 1) return
  scheduleTimes.value.splice(idx, 1)
  hasUnsavedChanges.value = true
}

// Convert UI checkbox state -> API payload ([] means "all selected")
const buildPayload = () => {
  const depts = isAllDeptsSelected.value ? [] : [...selectedDepartments.value]
  const sts = selectedStatuses.value.length === 2 ? [] : [...selectedStatuses.value]
  const lics = isAllLicenseStatusesSelected.value ? [] : [...selectedLicenseStatuses.value]
  const vers = isAllVersionsSelected.value ? [] : [...selectedVersions.value]
  const cleanedTimes = scheduleTimes.value
    .map(t => String(t || '').trim())
    .filter(t => /^\d{2}:\d{2}$/.test(t))
  return {
    schedule_enabled: !!scheduleEnabled.value,
    schedule_times: cleanedTimes.length ? cleanedTimes : ['06:00', '13:00'],
    departments: depts,
    statuses: sts,
    license_statuses: lics,
    iiko_versions: vers,
  }
}

const applyConfigToForm = (data) => {
  configState.value = {
    timeout_seconds: data.timeout_seconds || 3,
    is_running: !!data.is_running,
    last_run_started_at: data.last_run_started_at || null,
    last_run_finished_at: data.last_run_finished_at || null,
    last_run_trigger: data.last_run_trigger || '',
    total_targets: data.total_targets || 0,
    checked_count: data.checked_count || 0,
    online_count: data.online_count || 0,
    offline_count: data.offline_count || 0,
  }
  emit('running-change', !!data.is_running)

  scheduleEnabled.value = data.schedule_enabled !== undefined ? !!data.schedule_enabled : true
  scheduleTimes.value = Array.isArray(data.schedule_times) && data.schedule_times.length > 0
    ? [...data.schedule_times]
    : ['06:00', '13:00']
  selectedDepartments.value = Array.isArray(data.departments) && data.departments.length > 0
    ? [...data.departments]
    : [...allDepartments.value]
  selectedStatuses.value = Array.isArray(data.statuses) && data.statuses.length > 0
    ? [...data.statuses]
    : ['active', 'inactive']
  selectedLicenseStatuses.value = Array.isArray(data.license_statuses) && data.license_statuses.length > 0
    ? [...data.license_statuses]
    : licenseStatusOptions.map(o => o.value)
  selectedVersions.value = Array.isArray(data.iiko_versions) && data.iiko_versions.length > 0
    ? [...data.iiko_versions]
    : [...allVersions.value]

  previewCount.value = data.matching_count ?? 0
  hasUnsavedChanges.value = false
}

const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const startPolling = () => {
  stopPolling()
  pollTimer = setInterval(async () => {
    try {
      const res = await companiesApi.getServerCheckConfig()
      const data = res.data || {}
      const wasRunning = configState.value.is_running
      configState.value = {
        ...configState.value,
        is_running: !!data.is_running,
        last_run_started_at: data.last_run_started_at || null,
        last_run_finished_at: data.last_run_finished_at || null,
        last_run_trigger: data.last_run_trigger || '',
        total_targets: data.total_targets || 0,
        checked_count: data.checked_count || 0,
        online_count: data.online_count || 0,
        offline_count: data.offline_count || 0,
      }
      emit('running-change', !!data.is_running)

      if (wasRunning && !data.is_running) {
        stopPolling()
        toast.add({
          severity: 'success',
          summary: 'Проверка серверов завершена',
          detail: `Проверено: ${data.checked_count || 0} (доступно: ${data.online_count || 0}, недоступно: ${data.offline_count || 0})`,
          life: 4500,
        })
        emit('completed')
      }
    } catch (e) {
      // Ignore transient poll errors
    }
  }, 2000)
}

const loadConfig = async () => {
  loading.value = true
  versionSearch.value = ''
  try {
    const res = await companiesApi.getServerCheckConfig()
    applyConfigToForm(res.data || {})
    if (res.data?.is_running) {
      startPolling()
    }
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'Ошибка загрузки',
      detail: err?.response?.data?.detail || 'Не удалось загрузить настройки проверки серверов',
      life: 3500,
    })
  } finally {
    loading.value = false
  }
}

const hasEmptyCategory = () => {
  return (
    selectedDepartments.value.length === 0 ||
    selectedStatuses.value.length === 0 ||
    selectedLicenseStatuses.value.length === 0 ||
    (allVersions.value.length > 0 && selectedVersions.value.length === 0)
  )
}

const onFiltersEdited = () => {
  hasUnsavedChanges.value = true
  clearTimeout(previewTimer)
  if (hasEmptyCategory()) {
    previewCount.value = 0
    return
  }
  previewTimer = setTimeout(async () => {
    countingPreview.value = true
    try {
      const res = await companiesApi.previewServerCheckCount(buildPayload())
      previewCount.value = res.data?.matching_count ?? 0
    } catch (e) {
      // ignore
    } finally {
      countingPreview.value = false
    }
  }, 200)
}

watch(scheduleEnabled, () => {
  if (!loading.value) {
    hasUnsavedChanges.value = true
  }
})

const handleSave = async () => {
  if (hasEmptyCategory()) {
    toast.add({
      severity: 'warn',
      summary: 'Выберите параметры',
      detail: 'Отметьте хотя бы одно значение в каждой категории фильтров.',
      life: 3500,
    })
    return false
  }

  saving.value = true
  try {
    const res = await companiesApi.updateServerCheckConfig(buildPayload())
    applyConfigToForm(res.data || {})
    toast.add({
      severity: 'success',
      summary: 'Настройки сохранены',
      detail: `Под проверку попадает заведений: ${res.data?.matching_count ?? 0}`,
      life: 2500,
    })
    return true
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'Ошибка сохранения',
      detail: err?.response?.data?.detail || err.message || 'Не удалось сохранить настройки',
      life: 3500,
    })
    return false
  } finally {
    saving.value = false
  }
}

const handleRunNow = async () => {
  if (hasUnsavedChanges.value) {
    const saved = await handleSave()
    if (!saved) return
  }

  startingRun.value = true
  try {
    const res = await companiesApi.runServerCheckNow()
    const data = res.data || {}
    configState.value = {
      ...configState.value,
      is_running: !!data.is_running,
      last_run_started_at: data.last_run_started_at || null,
      last_run_finished_at: data.last_run_finished_at || null,
      last_run_trigger: data.last_run_trigger || 'manual',
      total_targets: data.total_targets || 0,
      checked_count: data.checked_count || 0,
      online_count: data.online_count || 0,
      offline_count: data.offline_count || 0,
    }
    emit('running-change', !!data.is_running)

    if (data.started) {
      toast.add({
        severity: 'info',
        summary: 'Проверка запущена',
        detail: `Фоновая проверка запущена для ${data.total_targets || 0} заведений.`,
        life: 3500,
      })
      startPolling()
    } else if (data.start_reason === 'already_running') {
      toast.add({
        severity: 'warn',
        summary: 'Уже выполняется',
        detail: 'Проверка серверов уже запущена, отслеживаем прогресс.',
        life: 3000,
      })
      startPolling()
    }
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'Ошибка запуска',
      detail: err?.response?.data?.detail || err.message || 'Не удалось запустить проверку',
      life: 3500,
    })
  } finally {
    startingRun.value = false
  }
}

const formatDateTime = (iso) => {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

watch(() => props.modelValue, (isOpen) => {
  if (isOpen) {
    loadConfig()
  } else if (!configState.value.is_running) {
    stopPolling()
  }
})

onUnmounted(() => {
  stopPolling()
  clearTimeout(previewTimer)
})
</script>
