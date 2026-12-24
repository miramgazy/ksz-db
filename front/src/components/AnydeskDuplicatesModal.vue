<template>
  <Dialog
    v-model:visible="visible"
    :modal="true"
    :dismissableMask="true"
    :style="{ width: '860px', maxWidth: '96vw' }"
  >
    <template #header>
      <div class="flex items-center justify-between gap-3 w-full pr-4">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-9 h-9 rounded-xl bg-amber-100 dark:bg-amber-950/70 text-amber-700 dark:text-amber-300 flex items-center justify-center shrink-0">
            <i class="pi pi-copy text-base"></i>
          </div>
          <div class="min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <h3 class="text-base font-bold text-slate-900 dark:text-slate-100 m-0 leading-tight">
                Дубликаты AnyDesk
              </h3>
              <span
                v-if="!loading"
                class="text-xs font-mono font-bold px-2 py-0.5 rounded-full border"
                :class="totalGroups > 0
                  ? 'bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-700'
                  : 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-700'"
              >
                {{ totalGroups }} групп • {{ totalRecords }} записей
              </span>
            </div>
            <p class="text-xs text-slate-500 dark:text-slate-400 m-0 mt-0.5">
              Одинаковые AnyDesk ID, привязанные к нескольким рабочим местам или заведениям
            </p>
          </div>
        </div>
      </div>
    </template>

    <div class="flex flex-col gap-3 py-1">
      <!-- Filter & Refresh Bar -->
      <div class="flex items-center justify-between gap-2 flex-wrap">
        <div class="relative flex-1 min-w-[220px]">
          <IconField iconPosition="left" class="w-full">
            <InputIcon class="pi pi-search text-xs text-slate-400" />
            <InputText
              v-model="searchQuery"
              placeholder="Фильтр по AnyDesk ID, заведению, городу, описанию..."
              class="w-full text-xs !pr-7"
            />
          </IconField>
          <button
            v-if="searchQuery"
            type="button"
            class="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer p-0.5"
            title="Очистить"
            @click="searchQuery = ''"
          >
            <i class="pi pi-times text-[10px]"></i>
          </button>
        </div>

        <Button
          icon="pi pi-refresh"
          label="Обновить"
          severity="secondary"
          outlined
          size="small"
          :loading="loading"
          class="!text-xs shrink-0"
          @click="loadDuplicates"
        />
      </div>

      <!-- Loading State -->
      <div v-if="loading && groups.length === 0" class="py-12 text-center text-slate-400">
        <i class="pi pi-spin pi-spinner text-2xl mb-2"></i>
        <p class="text-xs">Поиск дубликатов AnyDesk...</p>
      </div>

      <!-- Error State -->
      <div
        v-else-if="loadError"
        class="py-8 px-4 text-center flex flex-col items-center gap-2 text-rose-600 dark:text-rose-400"
      >
        <i class="pi pi-exclamation-triangle text-2xl"></i>
        <div class="font-semibold text-sm">Не удалось загрузить дубликаты</div>
        <p class="text-xs text-slate-500 dark:text-slate-400 m-0">{{ loadError }}</p>
      </div>

      <!-- Empty State (no duplicates) -->
      <div
        v-else-if="!loading && groups.length === 0"
        class="py-12 text-center flex flex-col items-center gap-2 text-slate-500 dark:text-slate-400"
      >
        <div class="w-12 h-12 rounded-2xl bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
          <i class="pi pi-check-circle text-2xl"></i>
        </div>
        <div class="font-semibold text-sm text-slate-800 dark:text-slate-200">Дубликаты не найдены</div>
        <p class="text-xs text-slate-400 dark:text-slate-500 m-0">
          Все сохранённые AnyDesk ID в базе уникальны.
        </p>
      </div>

      <!-- No matches for search filter -->
      <div
        v-else-if="filteredGroups.length === 0"
        class="py-10 text-center text-xs text-slate-400 dark:text-slate-500"
      >
        По запросу «{{ searchQuery }}» дубликатов не найдено.
      </div>

      <!-- Duplicate Groups List (block scroll container so cards never flex-shrink to 0px) -->
      <div v-else class="space-y-3 max-h-[62vh] overflow-y-auto pr-1">
        <div
          v-for="group in filteredGroups"
          :key="group.normalized_id"
          class="rounded-xl border border-slate-200 dark:border-slate-700/80 bg-white dark:bg-slate-900 overflow-hidden shadow-2xs"
        >
          <!-- Group Header -->
          <div class="px-3.5 py-2 bg-amber-50/70 dark:bg-amber-950/30 border-b border-amber-200/70 dark:border-amber-800/50 flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <i class="pi pi-desktop text-rose-500 text-xs shrink-0"></i>
              <QuickCopyBtn :text="group.display_id" label="AnyDesk ID">
                <span class="font-mono font-bold text-sm text-slate-900 dark:text-white tracking-wide">
                  {{ group.display_id }}
                </span>
              </QuickCopyBtn>
            </div>
            <span class="text-[11px] font-mono font-bold px-2 py-0.5 rounded-full bg-amber-100 dark:bg-amber-900/60 text-amber-800 dark:text-amber-200 shrink-0">
              {{ group.stations.length }} записи
            </span>
          </div>

          <!-- Stations inside this Duplicate Group -->
          <div class="divide-y divide-slate-100 dark:divide-slate-800">
            <div
              v-for="st in group.stations"
              :key="st.id"
              class="px-3.5 py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition"
            >
              <div class="flex flex-col min-w-0 gap-0.5">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <button
                    type="button"
                    class="text-left font-bold text-sm text-blue-600 dark:text-blue-400 hover:underline cursor-pointer truncate max-w-[340px]"
                    title="Открыть карточку заведения"
                    @click="emit('open-company', st.company)"
                  >
                    {{ st.company_place_name || `Заведение #${st.company}` }}
                  </button>
                  <Tag
                    :value="st.company_status ? 'Активный' : 'Неактивный'"
                    :severity="st.company_status ? 'success' : 'danger'"
                    class="!text-[9px] !px-1.5 !py-0 font-semibold"
                  />
                  <Tag
                    :value="st.company_software_type === 'ROSTA' ? 'Rosta' : 'iiko'"
                    :severity="st.company_software_type === 'ROSTA' ? 'success' : 'info'"
                    class="!text-[9px] !px-1.5 !py-0 font-mono font-bold"
                  />
                  <span v-if="st.company_city" class="text-[11px] text-slate-500 dark:text-slate-400 flex items-center gap-0.5">
                    <i class="pi pi-map-marker text-[9px] text-slate-400"></i>
                    {{ st.company_city }}
                  </span>
                </div>

                <div class="flex items-center gap-2.5 flex-wrap text-xs text-slate-600 dark:text-slate-300">
                  <span class="font-medium flex items-center gap-1">
                    <i class="pi pi-tag text-[10px] text-slate-400"></i>
                    {{ st.description || 'Рабочее место' }}
                  </span>
                  <span class="text-slate-300 dark:text-slate-600">•</span>
                  <span
                    class="text-[11px] font-mono flex items-center gap-1"
                    :class="st.has_password ? 'text-emerald-600 dark:text-emerald-400' : 'text-slate-400 dark:text-slate-500 italic'"
                  >
                    <i v-if="st.has_password" class="pi pi-key text-[10px]"></i>
                    {{ st.has_password ? 'пароль задан' : 'без пароля' }}
                  </span>
                  <span v-if="st.updated_at" class="text-[11px] font-mono text-slate-400 dark:text-slate-500">
                    • обн. {{ formatDate(st.updated_at) }}
                  </span>
                </div>
              </div>

              <!-- Row Actions -->
              <div class="flex items-center gap-1 shrink-0 self-end sm:self-center">
                <Button
                  v-if="authStore.canEdit"
                  icon="pi pi-pencil"
                  severity="secondary"
                  text
                  rounded
                  size="small"
                  title="Редактировать / переназначить заведение"
                  @click="emit('edit-station', st)"
                />
                <Button
                  v-if="authStore.canEdit"
                  icon="pi pi-trash"
                  label="Удалить"
                  severity="danger"
                  outlined
                  size="small"
                  :loading="deletingId === st.id"
                  class="!text-xs !py-1 !px-2.5"
                  title="Удалить эту запись дубликата"
                  @click="confirmDeleteStation(st, group)"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="flex justify-end">
        <Button label="Закрыть" severity="secondary" text size="small" @click="visible = false" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import Tag from 'primevue/tag'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'
import { useAuthStore } from '../stores/auth'
import { anydeskApi } from '../api/anydesk'
import QuickCopyBtn from './QuickCopyBtn.vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:modelValue', 'changed', 'open-company', 'edit-station'])

const toast = useToast()
const confirm = useConfirm()
const authStore = useAuthStore()

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const loading = ref(false)
const loadError = ref('')
const deletingId = ref(null)
const groups = ref([])
const searchQuery = ref('')

const totalGroups = computed(() => groups.value.length)
const totalRecords = computed(() =>
  groups.value.reduce((acc, g) => acc + (g.stations?.length || 0), 0)
)

const filteredGroups = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return groups.value
  const cleanQ = q.replace(/\s+/g, '')
  return groups.value.filter((g) => {
    if (g.normalized_id.includes(cleanQ) || (g.display_id || '').toLowerCase().includes(q)) {
      return true
    }
    return (g.stations || []).some((st) =>
      (st.company_place_name || '').toLowerCase().includes(q) ||
      (st.company_city || '').toLowerCase().includes(q) ||
      (st.description || '').toLowerCase().includes(q)
    )
  })
})

const formatDate = (iso) => {
  if (!iso) return ''
  try {
    const d = new Date(iso)
    const dd = String(d.getDate()).padStart(2, '0')
    const mm = String(d.getMonth() + 1).padStart(2, '0')
    const yy = d.getFullYear()
    return `${dd}.${mm}.${yy}`
  } catch (e) {
    return ''
  }
}

const loadDuplicates = async () => {
  loading.value = true
  loadError.value = ''
  try {
    const res = await anydeskApi.getDuplicates()
    groups.value = res.data?.groups || []
  } catch (err) {
    loadError.value = err.response?.data?.detail || err.message || 'Ошибка сервера'
    toast.add({
      severity: 'error',
      summary: 'Ошибка',
      detail: 'Не удалось загрузить список дубликатов AnyDesk',
      life: 3500,
    })
  } finally {
    loading.value = false
  }
}

const confirmDeleteStation = (station, group) => {
  confirm.require({
    message: `Удалить запись AnyDesk «${station.anydesk_id}» (${station.description || 'Рабочее место'}) у заведения «${station.company_place_name || `#${station.company}`}»?`,
    header: 'Удаление дубликата AnyDesk',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'Удалить',
    rejectLabel: 'Отмена',
    acceptClass: 'p-button-danger',
    accept: async () => {
      deletingId.value = station.id
      try {
        await anydeskApi.deleteAnydeskStation(station.id)
        const idx = group.stations.findIndex((s) => s.id === station.id)
        if (idx !== -1) {
          group.stations.splice(idx, 1)
        }
        // If fewer than 2 records remain in this group, it's no longer a duplicate
        if (group.stations.length < 2) {
          const gIdx = groups.value.findIndex((g) => g.normalized_id === group.normalized_id)
          if (gIdx !== -1) {
            groups.value.splice(gIdx, 1)
          }
        }
        toast.add({
          severity: 'success',
          summary: 'Дубликат удалён',
          detail: `Запись ${station.anydesk_id} у «${station.company_place_name || `#${station.company}`}» удалена.`,
          life: 3000,
        })
        emit('changed', { totalGroups: groups.value.length })
      } catch (err) {
        toast.add({
          severity: 'error',
          summary: 'Ошибка удаления',
          detail: err.response?.data?.detail || err.message,
          life: 4000,
        })
      } finally {
        deletingId.value = null
      }
    },
  })
}

watch(() => props.modelValue, (isOpen) => {
  if (isOpen) {
    searchQuery.value = ''
    loadDuplicates()
  }
})

defineExpose({ loadDuplicates })
</script>
