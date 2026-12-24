<template>
  <Dialog
    v-model:visible="visible"
    :header="isEdit ? 'Редактировать подключение AnyDesk' : 'Добавить подключение AnyDesk'"
    :modal="true"
    :style="{ width: allowCompanyChange ? '540px' : '480px', maxWidth: '95vw' }"
  >
    <div class="flex flex-col gap-4 py-2">
      <!-- Company Reassignment Section (on "Все AnyDesk" page) -->
      <div
        v-if="allowCompanyChange"
        class="p-3 bg-slate-50/70 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 rounded-xl flex flex-col gap-2.5"
      >
        <div class="flex items-center justify-between gap-2">
          <label class="text-xs font-bold text-slate-700 dark:text-slate-200 uppercase tracking-wide flex items-center gap-1.5">
            <i class="pi pi-building text-blue-600 dark:text-blue-400 text-xs"></i>
            <span>Заведение <span class="text-rose-500">*</span></span>
          </label>
          <span
            v-if="isCompanyChanged"
            class="inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950/70 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-700"
          >
            <i class="pi pi-arrow-right-arrow-left text-[9px]"></i>
            Переназначено
          </span>
        </div>

        <!-- Current / Selected Company Preview -->
        <div
          v-if="selectedCompany"
          class="p-2.5 rounded-lg border flex items-center justify-between gap-2 transition-colors"
          :class="isCompanyChanged
            ? 'bg-amber-50/80 dark:bg-amber-950/40 border-amber-300 dark:border-amber-700'
            : 'bg-blue-50/70 dark:bg-blue-950/40 border-blue-200 dark:border-blue-800/80'"
        >
          <div class="flex flex-col min-w-0">
            <div class="flex items-center gap-1.5 flex-wrap">
              <span
                class="font-bold text-sm truncate"
                :class="isCompanyChanged ? 'text-amber-900 dark:text-amber-200' : 'text-blue-800 dark:text-blue-200'"
              >
                {{ selectedCompany.place_name }}
              </span>
              <Tag
                :value="selectedCompany.software_type === 'ROSTA' ? 'Rosta' : 'iiko'"
                :severity="selectedCompany.software_type === 'ROSTA' ? 'success' : 'info'"
                class="!text-[9px] !px-1.5 !py-0 font-bold font-mono"
              />
              <Tag
                v-if="selectedCompany.node_type === 'CHAIN'"
                value="Chain"
                severity="warn"
                class="!text-[9px] !px-1.5 !py-0 font-bold"
              />
            </div>
            <div class="text-[11px] text-slate-600 dark:text-slate-400 mt-0.5 truncate">
              <span>{{ selectedCompany.city || 'Город не указан' }}</span>
              <span v-if="selectedCompany.company_name"> • {{ selectedCompany.company_name }}</span>
            </div>
          </div>

          <Button
            v-if="isCompanyChanged && initialCompany"
            icon="pi pi-undo"
            severity="secondary"
            text
            rounded
            size="small"
            title="Вернуть прежнее заведение"
            @click="revertCompany"
          />
        </div>

        <div v-else class="text-xs text-slate-400 italic">
          Заведение не выбрано. Найдите нужное заведение ниже.
        </div>

        <!-- Search Input for Reassigning Company -->
        <div class="flex flex-col gap-1.5">
          <div class="relative">
            <IconField iconPosition="left" class="w-full">
              <InputIcon :class="searchingCompanies ? 'pi pi-spin pi-spinner text-blue-500 text-xs' : 'pi pi-search text-xs text-slate-400'" />
              <InputText
                v-model="companySearchQuery"
                placeholder="Поиск заведения для переназначения (название, город, сервер, CRM)..."
                class="w-full text-xs !pr-7"
                autocomplete="off"
                @input="onSearchCompanies"
              />
            </IconField>
            <button
              v-if="companySearchQuery"
              type="button"
              class="absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition cursor-pointer p-0.5"
              title="Очистить поиск"
              @click="clearCompanySearch"
            >
              <i class="pi pi-times text-[10px]"></i>
            </button>
          </div>

          <!-- Search Results -->
          <div
            v-if="companyResults.length > 0"
            class="max-h-44 overflow-y-auto border border-slate-200 dark:border-slate-700 rounded-lg divide-y divide-slate-100 dark:divide-slate-800 bg-white dark:bg-slate-900 shadow-md"
          >
            <div
              v-for="c in companyResults"
              :key="c.id"
              class="px-2.5 py-2 hover:bg-blue-50/70 dark:hover:bg-slate-800 cursor-pointer transition flex items-center justify-between gap-2"
              :class="String(c.id) === String(form.company) ? 'bg-blue-50/60 dark:bg-blue-950/40' : ''"
              @click="selectCompany(c)"
            >
              <div class="flex flex-col min-w-0">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <span class="font-semibold text-xs text-slate-900 dark:text-slate-100 truncate">
                    {{ c.place_name }}
                  </span>
                  <Tag
                    :value="c.software_type === 'ROSTA' ? 'Rosta' : 'iiko'"
                    :severity="c.software_type === 'ROSTA' ? 'success' : 'info'"
                    class="!text-[9px] !px-1.5 !py-0 font-mono"
                  />
                  <Tag
                    v-if="c.node_type === 'CHAIN'"
                    value="Chain"
                    severity="warn"
                    class="!text-[9px] !px-1.5 !py-0"
                  />
                  <Tag
                    v-if="c.status === false"
                    value="Неактив."
                    severity="danger"
                    class="!text-[9px] !px-1.5 !py-0"
                  />
                </div>
                <div class="text-[11px] text-slate-500 dark:text-slate-400 truncate mt-0.5">
                  {{ c.city || 'Без города' }}
                  <span v-if="c.company_name"> • {{ c.company_name }}</span>
                  <span v-if="c.server_name" class="font-mono"> • {{ c.server_name }}</span>
                </div>
              </div>
              <i
                v-if="String(c.id) === String(form.company)"
                class="pi pi-check text-blue-600 dark:text-blue-400 text-xs shrink-0"
              ></i>
            </div>
          </div>

          <div
            v-else-if="companySearchDone && companySearchQuery.trim().length >= 2 && !searchingCompanies"
            class="text-[11px] text-slate-400 dark:text-slate-500 italic px-1"
          >
            Заведения по запросу «{{ companySearchQuery.trim() }}» не найдены.
          </div>
        </div>
      </div>

      <!-- Description -->
      <div>
        <label class="block text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase mb-1">
          Описание рабочего места / ПК <span class="text-rose-500">*</span>
        </label>
        <InputText
          v-model="form.description"
          placeholder="Например: Сервер, Касса 1, Бар, Ресепшн"
          class="w-full"
        />
      </div>

      <!-- AnyDesk ID with OCR trigger -->
      <div>
        <div class="flex justify-between items-center mb-1">
          <label class="block text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase">
            AnyDesk ID <span class="text-rose-500">*</span>
          </label>
          <Button
            label="Распознать из скриншота (OCR)"
            icon="pi pi-camera"
            text
            size="small"
            class="!p-0 !text-xs text-blue-600 dark:text-blue-400 hover:text-blue-800"
            @click="showOcr = true"
          />
        </div>
        <InputText
          v-model="form.anydesk_id"
          placeholder="9 или 10 цифр (например: 794855272)"
          class="w-full font-mono text-base"
        />
      </div>

      <!-- AnyDesk Password with generator trigger -->
      <div>
        <div class="flex justify-between items-center mb-1">
          <label class="block text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase">
            Пароль неконтролируемого доступа
          </label>
          <Button
            label="Сгенерировать пароль"
            icon="pi pi-key"
            text
            size="small"
            class="!p-0 !text-xs text-blue-600 dark:text-blue-400 hover:text-blue-800"
            @click="showPassGen = true"
          />
        </div>
        <InputText
          v-model="form.any_pass"
          placeholder="Пароль для прямого подключения"
          class="w-full font-mono text-base"
        />
      </div>
    </div>

    <template #footer>
      <div class="flex justify-end gap-2">
        <Button label="Отмена" severity="secondary" text @click="visible = false" />
        <Button
          :label="isEdit ? 'Сохранить' : 'Добавить'"
          icon="pi pi-check"
          :loading="saving"
          @click="save"
        />
      </div>
    </template>

    <!-- Sub-modals -->
    <OcrModal v-model="showOcr" @recognized="(id) => form.anydesk_id = id" />
    <PasswordGeneratorModal v-model="showPassGen" :can-select="true" @selected="(p) => form.any_pass = p" />
  </Dialog>
</template>

<script setup>
import { ref, watch, computed, onUnmounted } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import Tag from 'primevue/tag'
import { useToast } from 'primevue/usetoast'
import OcrModal from './OcrModal.vue'
import PasswordGeneratorModal from './PasswordGeneratorModal.vue'
import { anydeskApi } from '../api/anydesk'
import { companiesApi } from '../api/companies'

const props = defineProps({
  modelValue: Boolean,
  companyId: [Number, String],
  station: Object,
  allowCompanyChange: {
    type: Boolean,
    default: false,
  },
})
const emit = defineEmits(['update:modelValue', 'saved'])

const toast = useToast()
const visible = ref(props.modelValue)
watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    syncFormFromProps()
  } else {
    clearCompanySearch()
  }
})
watch(visible, (val) => emit('update:modelValue', val))

const isEdit = computed(() => !!props.station?.id)
const saving = ref(false)
const showOcr = ref(false)
const showPassGen = ref(false)

const form = ref({
  company: null,
  description: '',
  anydesk_id: '',
  any_pass: '',
})

const initialCompany = ref(null)
const selectedCompany = ref(null)
const companySearchQuery = ref('')
const companyResults = ref([])
const searchingCompanies = ref(false)
const companySearchDone = ref(false)
let companySearchTimeout = null

const isCompanyChanged = computed(() => {
  if (!initialCompany.value?.id || !form.value.company) return false
  return String(form.value.company) !== String(initialCompany.value.id)
})

const syncFormFromProps = () => {
  clearCompanySearch()
  const st = props.station
  if (st) {
    form.value = {
      company: st.company ?? props.companyId ?? null,
      description: st.description || '',
      anydesk_id: st.anydesk_id || '',
      any_pass: st.any_pass || '',
    }
    if (st.company) {
      const compInfo = {
        id: st.company,
        place_name: st.company_place_name || `Заведение #${st.company}`,
        city: st.company_city || '',
        software_type: st.company_software_type || 'IIKO',
        company_name: '',
        node_type: 'RMS',
      }
      initialCompany.value = compInfo
      selectedCompany.value = compInfo
    } else {
      initialCompany.value = null
      selectedCompany.value = null
    }
  } else {
    form.value = {
      company: props.companyId ?? null,
      description: '',
      anydesk_id: '',
      any_pass: '',
    }
    initialCompany.value = null
    selectedCompany.value = null
  }
}

watch(() => props.station, () => {
  syncFormFromProps()
}, { immediate: true })

const clearCompanySearch = () => {
  clearTimeout(companySearchTimeout)
  companySearchQuery.value = ''
  companyResults.value = []
  companySearchDone.value = false
  searchingCompanies.value = false
}

const onSearchCompanies = () => {
  clearTimeout(companySearchTimeout)
  const q = companySearchQuery.value.trim()
  if (q.length < 2) {
    companyResults.value = []
    companySearchDone.value = false
    searchingCompanies.value = false
    return
  }
  searchingCompanies.value = true
  companySearchDone.value = false
  companySearchTimeout = setTimeout(async () => {
    try {
      const res = await companiesApi.getCompanies({ search: q, page_size: 20 })
      companyResults.value = res.data?.results || res.data || []
      companySearchDone.value = true
    } catch (e) {
      companyResults.value = []
    } finally {
      searchingCompanies.value = false
    }
  }, 250)
}

const selectCompany = (company) => {
  form.value.company = company.id
  selectedCompany.value = {
    id: company.id,
    place_name: company.place_name,
    city: company.city || '',
    software_type: company.software_type || 'IIKO',
    company_name: company.company_name || '',
    node_type: company.node_type || 'RMS',
  }
  clearCompanySearch()
}

const revertCompany = () => {
  if (!initialCompany.value) return
  form.value.company = initialCompany.value.id
  selectedCompany.value = { ...initialCompany.value }
  clearCompanySearch()
}

const save = async () => {
  const targetCompanyId = props.allowCompanyChange
    ? form.value.company
    : (props.companyId ?? props.station?.company)

  if (!targetCompanyId) {
    toast.add({ severity: 'warn', summary: 'Ошибка', detail: 'Выберите заведение.', life: 3000 })
    return
  }
  if (!form.value.description.trim()) {
    toast.add({ severity: 'warn', summary: 'Ошибка', detail: 'Укажите описание рабочего места.', life: 3000 })
    return
  }
  if (!form.value.anydesk_id.trim()) {
    toast.add({ severity: 'warn', summary: 'Ошибка', detail: 'Укажите AnyDesk ID.', life: 3000 })
    return
  }

  saving.value = true
  try {
    const payload = {
      description: form.value.description.trim(),
      anydesk_id: form.value.anydesk_id.trim(),
      any_pass: form.value.any_pass,
      company: targetCompanyId,
    }

    if (isEdit.value) {
      const reassigned = props.allowCompanyChange && isCompanyChanged.value
      await anydeskApi.updateAnydeskStation(props.station.id, payload)
      toast.add({
        severity: 'success',
        summary: 'Успешно',
        detail: reassigned && selectedCompany.value?.place_name
          ? `Подключение AnyDesk переназначено на «${selectedCompany.value.place_name}».`
          : 'Подключение AnyDesk обновлено.',
        life: 3500,
      })
    } else {
      await anydeskApi.createAnydeskStation(payload)
      toast.add({ severity: 'success', summary: 'Успешно', detail: 'Подключение AnyDesk добавлено.', life: 3000 })
    }
    emit('saved')
    visible.value = false
  } catch (err) {
    const detail = err.response?.data ? (typeof err.response.data === 'object' ? JSON.stringify(err.response.data) : err.response.data) : err.message
    toast.add({ severity: 'error', summary: 'Ошибка сохранения', detail, life: 4000 })
  } finally {
    saving.value = false
  }
}

onUnmounted(() => {
  clearTimeout(companySearchTimeout)
})
</script>
