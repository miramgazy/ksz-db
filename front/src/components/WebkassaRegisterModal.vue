<template>
  <Dialog
    :visible="visible"
    modal
    dismissableMask
    :style="{ width: '640px', maxWidth: '95vw' }"
    :header="modalHeader"
    @update:visible="emit('update:visible', $event)"
  >
    <div class="flex flex-col gap-4 text-xs">
      <!-- Main Register Fields -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 p-3 bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 rounded-lg">
        <!-- Register Name -->
        <div>
          <label for="wk_name" class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
            Название кассы <span class="text-rose-500">*</span>
          </label>
          <InputText
            id="wk_name"
            v-model="form.name"
            placeholder="Например: Касса №1 / Бар"
            class="w-full text-xs"
          />
        </div>

        <!-- SWK Serial Number -->
        <div>
          <label for="wk_serial" class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
            SWK Номер (заводской) <span class="text-rose-500">*</span>
          </label>
          <div class="flex items-center gap-1.5">
            <InputText
              id="wk_serial"
              v-model="form.serial_number"
              placeholder="Например: SWK00123456"
              class="w-full font-mono text-xs font-bold"
            />
            <QuickCopyBtn
              v-if="isEditMode && form.serial_number"
              :text="form.serial_number"
              label="SWK Номер"
            />
          </div>
        </div>

        <!-- WebKassa Login -->
        <div class="sm:col-span-2">
          <label for="wk_login" class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
            Логин WebKassa
          </label>
          <div class="flex items-center gap-1.5">
            <InputText
              id="wk_login"
              v-model="form.login"
              placeholder="Например: user@company.kz или логин кассы"
              class="w-full font-mono text-xs"
              autocomplete="off"
            />
            <QuickCopyBtn
              v-if="form.login && form.login.trim()"
              :text="form.login.trim()"
              label="Логин WebKassa"
              title="Скопировать логин WebKassa"
            >
              <span class="sr-only">Копировать логин</span>
            </QuickCopyBtn>
          </div>
        </div>

        <!-- CTO -->
        <div>
          <label class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
            Обслуживающее ЦТО
          </label>
          <Select
            v-model="form.cto"
            :options="ctoOptions"
            editable
            placeholder="Выберите или введите ЦТО"
            class="w-full text-xs"
          />
        </div>

        <!-- Status -->
        <div>
          <label class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
            Статус кассы
          </label>
          <Select
            v-model="form.status"
            :options="statusOptions"
            editable
            placeholder="Готова к работе"
            class="w-full text-xs"
          />
        </div>

        <!-- OFD -->
        <div>
          <label class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
            ОФД
          </label>
          <Select
            v-model="form.ofd"
            :options="ofdOptions"
            editable
            placeholder="Выберите или введите ОФД"
            class="w-full text-xs"
          />
        </div>

        <!-- Expiration Date + Quick Renew Presets -->
        <div>
          <label for="reg_expires_at_input" class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
            Срок действия:
          </label>
          <div class="flex items-center gap-1.5 flex-wrap">
            <input
              id="reg_expires_at_input"
              type="date"
              v-model="editExpiresAt"
              class="px-2 py-1 text-xs border border-slate-300 dark:border-slate-700 dark:bg-slate-900 dark:text-white rounded-md font-mono font-bold focus:outline-hidden focus:ring-1 focus:ring-blue-500 cursor-pointer"
              @input="selectedRenewPreset = null"
            />
            <span
              v-if="editExpiresAt"
              class="text-[10px] font-mono font-semibold"
              :class="computedExpirationClass"
            >
              {{ computedDaysRemainingText }}
            </span>
          </div>

          <!-- Quick renew preset buttons -->
          <div class="mt-1.5 flex items-center gap-1 flex-wrap">
            <button
              type="button"
              class="px-2 py-0.5 text-[11px] font-medium rounded border transition cursor-pointer"
              :class="selectedRenewPreset === 1
                ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-700'"
              @click="applyQuickRenew(1)"
              title="Продлить на 1 месяц"
            >
              +1мес
            </button>
            <button
              type="button"
              class="px-2 py-0.5 text-[11px] font-medium rounded border transition cursor-pointer"
              :class="selectedRenewPreset === 6
                ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-700'"
              @click="applyQuickRenew(6)"
              title="Продлить на 6 месяцев"
            >
              +6мес
            </button>
            <button
              type="button"
              class="px-2 py-0.5 text-[11px] font-medium rounded border transition cursor-pointer"
              :class="selectedRenewPreset === 12
                ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-700'"
              @click="applyQuickRenew(12)"
              title="Продлить на 1 год (12 месяцев)"
            >
              +1год
            </button>
            <button
              v-if="editExpiresAt !== initialExpiresAt"
              type="button"
              class="px-1.5 py-0.5 text-[10px] text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 rounded border border-transparent hover:border-slate-300 dark:hover:border-slate-700 transition cursor-pointer ml-auto"
              @click="resetExpiresAt"
              title="Вернуть исходную дату"
            >
              <i class="pi pi-undo text-[9px]"></i>
            </button>
          </div>
        </div>

        <!-- Organization & BIN/IIN -->
        <div class="sm:col-span-2 pt-2 border-t border-slate-200 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-3 gap-2.5">
          <div class="sm:col-span-2">
            <label for="wk_org" class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
              Организация (из WebKassa)
            </label>
            <InputText
              id="wk_org"
              v-model="form.organization"
              placeholder="ИП / ТОО..."
              class="w-full text-xs"
            />
          </div>

          <div>
            <label for="wk_bin" class="text-slate-500 dark:text-slate-400 font-semibold block mb-1">
              БИН / ИИН
            </label>
            <InputText
              id="wk_bin"
              v-model="form.bin_iin"
              placeholder="12 цифр"
              maxlength="30"
              class="w-full font-mono text-xs"
            />
          </div>
        </div>

        <!-- Active / Inactive Status Toggle -->
        <div class="sm:col-span-2 pt-2 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <Checkbox v-model="editIsActive" :binary="true" inputId="reg_is_active_cb" />
            <label for="reg_is_active_cb" class="font-bold text-slate-800 dark:text-slate-200 cursor-pointer text-xs select-none">
              Активная касса
            </label>
          </div>
          <Tag
            :value="editIsActive ? 'Активна' : 'Не активна'"
            :severity="editIsActive ? 'success' : 'secondary'"
            class="!text-[11px] !px-2 !py-0.5 font-bold"
          />
        </div>
      </div>

      <!-- Company Assignment Section -->
      <div class="p-3 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg flex flex-col gap-3">
        <div class="flex items-center justify-between">
          <span class="font-bold text-slate-800 dark:text-slate-200 text-xs uppercase tracking-wide flex items-center gap-1.5">
            <i class="pi pi-building text-blue-600 dark:text-blue-400"></i>
            Привязка к заведению / сети
          </span>
          <span
            v-if="isEditMode && register?.auto_matched && register?.company"
            class="text-[10px] font-semibold text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-200 dark:border-emerald-800"
          >
            Автоматически по БИН
          </span>
        </div>

        <!-- Currently linked company preview -->
        <div v-if="selectedCompany" class="p-2.5 bg-blue-50/60 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900 rounded-lg flex items-center justify-between gap-3">
          <div class="flex flex-col min-w-0">
            <div class="font-bold text-blue-700 dark:text-blue-300 text-sm truncate flex items-center gap-1.5">
              <span>{{ selectedCompany.place_name }}</span>
              <Tag
                v-if="selectedCompany.node_type === 'CHAIN'"
                value="Сеть (Chain)"
                severity="warn"
                class="!text-[9px] !px-1.5 font-bold"
              />
            </div>
            <div class="text-[11px] text-slate-600 dark:text-slate-400 mt-0.5">
              {{ selectedCompany.company_name || 'Без юр. лица' }} • {{ selectedCompany.city || 'Город не указан' }}
              <span v-if="selectedCompany.bin" class="font-mono ml-1 font-semibold text-slate-700 dark:text-slate-300">(БИН: {{ selectedCompany.bin }})</span>
            </div>
          </div>

          <Button
            icon="pi pi-times"
            severity="danger"
            text
            rounded
            size="small"
            title="Отвязать заведение"
            @click="unlinkCompany"
          />
        </div>

        <div v-else class="text-slate-400 italic text-[11px]">
          Касса не привязана ни к одному заведению. Выберите заведение ниже для привязки.
        </div>

        <!-- Company Search / Selection -->
        <div class="flex flex-col gap-1.5">
          <label class="font-semibold text-slate-700 dark:text-slate-300 text-[11px]">
            {{ selectedCompany ? 'Сменить заведение:' : 'Найти и привязать заведение:' }}
          </label>
          <div class="relative">
            <IconField iconPosition="left" class="w-full">
              <InputIcon class="pi pi-search text-xs text-slate-400" />
              <InputText
                v-model="companySearchQuery"
                placeholder="Поиск заведения по названию, юр. лицу, БИН или городу..."
                class="w-full text-xs"
                @input="onSearchCompanies"
              />
            </IconField>
          </div>

          <!-- Search Results List -->
          <div
            v-if="companyResults.length > 0"
            class="max-h-40 overflow-y-auto border border-slate-200 dark:border-slate-700 rounded-lg divide-y divide-slate-100 dark:divide-slate-800 bg-white dark:bg-slate-900 shadow-sm mt-1"
          >
            <div
              v-for="c in companyResults"
              :key="c.id"
              class="p-2 hover:bg-slate-100 dark:hover:bg-slate-800/80 cursor-pointer transition flex items-center justify-between gap-2"
              @click="selectCompany(c)"
            >
              <div class="flex flex-col min-w-0">
                <span class="font-bold text-slate-800 dark:text-slate-100 truncate flex items-center gap-1.5">
                  {{ c.place_name }}
                  <span v-if="c.node_type === 'CHAIN'" class="text-[9px] bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300 px-1 rounded font-bold">Сеть</span>
                </span>
                <span class="text-[10px] text-slate-500 truncate">
                  {{ c.company_name || '—' }} • {{ c.city || '—' }} <span v-if="c.bin" class="font-mono font-semibold">(БИН: {{ c.bin }})</span>
                </span>
              </div>
              <Button
                label="Выбрать"
                icon="pi pi-check"
                size="small"
                severity="primary"
                text
                class="!text-xs !py-1 !px-2 shrink-0"
              />
            </div>
          </div>

          <!-- Save BIN to Company Checkbox -->
          <div v-if="selectedCompany && form.bin_iin.trim() && selectedCompany.bin !== form.bin_iin.trim()" class="flex items-center gap-2 mt-1 p-2 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded">
            <input
              type="checkbox"
              id="syncBinCheckbox"
              v-model="syncBinToCompany"
              class="rounded border-amber-400 text-blue-600 focus:ring-blue-500 cursor-pointer"
            />
            <label for="syncBinCheckbox" class="text-[11px] text-amber-900 dark:text-amber-300 cursor-pointer">
              Записать БИН кассы (<strong>{{ form.bin_iin.trim() }}</strong>) в карточку заведения <strong>«{{ selectedCompany.place_name }}»</strong>
            </label>
          </div>
        </div>
      </div>

      <!-- Comment Section -->
      <div>
        <label class="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
          Примечание инженера
        </label>
        <textarea
          v-model="editComment"
          rows="2"
          placeholder="Произвольный комментарий к кассе..."
          class="w-full text-xs p-2 border border-slate-300 dark:border-slate-700 rounded-lg bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-100 focus:outline-hidden focus:ring-1 focus:ring-blue-500"
        ></textarea>
      </div>
    </div>

    <template #footer>
      <div class="flex justify-between items-center w-full">
        <Button
          label="Отмена"
          severity="secondary"
          text
          size="small"
          :disabled="saving || checkingSameBin"
          @click="emit('update:visible', false)"
        />

        <Button
          :label="isEditMode ? 'Сохранить изменения' : 'Создать кассу'"
          :icon="isEditMode ? 'pi pi-check' : 'pi pi-plus'"
          severity="primary"
          size="small"
          :loading="saving || checkingSameBin"
          @click="saveChanges"
        />
      </div>
    </template>
  </Dialog>

  <!-- Confirmation Dialog: Propagate Login to Same BIN Registers -->
  <Dialog
    v-model:visible="showSameBinModal"
    modal
    :closable="!saving"
    :dismissableMask="!saving"
    :style="{ width: '480px', maxWidth: '95vw' }"
    header="Совпадение по БИН / ИИН"
  >
    <div class="flex flex-col gap-3 text-xs">
      <div class="flex items-start gap-2.5 p-3 rounded-lg bg-blue-50/80 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800/80">
        <i class="pi pi-info-circle text-blue-600 dark:text-blue-400 text-base shrink-0 mt-0.5"></i>
        <div class="text-slate-700 dark:text-slate-200 leading-relaxed">
          Найдено ещё <strong class="text-blue-700 dark:text-blue-300 font-mono text-sm">{{ sameBinMatchData.count }}</strong>
          {{ pluralizeRegisters(sameBinMatchData.count) }} WebKassa с таким же БИН / ИИН
          <span class="font-mono font-bold text-slate-900 dark:text-white">{{ sameBinMatchData.bin_iin }}</span>.
          <div class="mt-1.5">
            Заполнить поле <strong>«Логин»</strong> значением
            <span class="font-mono font-bold px-1.5 py-0.5 rounded bg-white dark:bg-slate-900 border border-blue-200 dark:border-blue-800 text-blue-700 dark:text-blue-300">
              {{ pendingSavePayload?.login }}
            </span>
            всем этим кассам?
          </div>
        </div>
      </div>

      <!-- Preview list of matched registers -->
      <div
        v-if="sameBinMatchData.samples && sameBinMatchData.samples.length"
        class="border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden"
      >
        <div class="px-2.5 py-1.5 bg-slate-50 dark:bg-slate-900/70 border-b border-slate-200 dark:border-slate-800 text-[11px] font-semibold text-slate-500 dark:text-slate-400">
          Кассы с совпадающим БИН ({{ sameBinMatchData.count }}):
        </div>
        <div class="max-h-40 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
          <div
            v-for="item in sameBinMatchData.samples"
            :key="item.id"
            class="px-2.5 py-1.5 flex items-center justify-between gap-2 bg-white dark:bg-slate-900/40"
          >
            <div class="min-w-0">
              <div class="font-semibold text-slate-800 dark:text-slate-200 truncate">{{ item.name }}</div>
              <div class="font-mono text-[10px] text-slate-500 dark:text-slate-400">{{ item.serial_number }}</div>
            </div>
            <span
              v-if="item.login"
              class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800 shrink-0 max-w-[150px] truncate"
              :title="`Текущий логин: ${item.login}`"
            >
              {{ item.login }}
            </span>
            <span v-else class="text-[10px] text-slate-400 italic shrink-0">без логина</span>
          </div>
        </div>
        <div
          v-if="sameBinMatchData.count > sameBinMatchData.samples.length"
          class="px-2.5 py-1 bg-slate-50 dark:bg-slate-900/70 border-t border-slate-200 dark:border-slate-800 text-[10px] text-slate-500 dark:text-slate-400 text-center"
        >
          и ещё {{ sameBinMatchData.count - sameBinMatchData.samples.length }} ...
        </div>
      </div>
    </div>

    <template #footer>
      <div class="flex items-center justify-between gap-2 w-full flex-wrap">
        <Button
          label="Отмена"
          severity="secondary"
          text
          size="small"
          :disabled="saving"
          @click="cancelSameBinModal"
        />
        <div class="flex items-center gap-2">
          <Button
            label="Только этой кассе"
            severity="secondary"
            outlined
            size="small"
            :disabled="saving"
            @click="confirmSameBinApply(false)"
          />
          <Button
            :label="`Да, заполнить всем (${sameBinMatchData.count})`"
            icon="pi pi-check"
            severity="primary"
            size="small"
            :loading="saving"
            @click="confirmSameBinApply(true)"
          />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import Select from 'primevue/select'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import Tag from 'primevue/tag'
import Checkbox from 'primevue/checkbox'
import { useToast } from 'primevue/usetoast'
import QuickCopyBtn from './QuickCopyBtn.vue'
import { webkassaApi } from '../api/webkassa'
import { companiesApi } from '../api/companies'
import { formatDaysRemaining } from '../utils/expiration'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false,
  },
  register: {
    type: Object,
    default: null,
  },
  defaultCompany: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['update:visible', 'saved'])

const toast = useToast()

const isEditMode = computed(() => Boolean(props.register?.id))

const modalHeader = computed(() => {
  if (isEditMode.value) {
    return props.register?.serial_number ? `Касса ${props.register.serial_number}` : 'Редактирование кассы WebKassa'
  }
  return 'Новая касса WebKassa'
})

const saving = ref(false)
const checkingSameBin = ref(false)
const showSameBinModal = ref(false)
const sameBinMatchData = ref({ count: 0, bin_iin: '', samples: [] })
const pendingSavePayload = ref(null)
const initialLogin = ref('')
const form = ref({
  name: '',
  serial_number: '',
  login: '',
  cto: '',
  status: 'Готова к работе',
  ofd: '',
  organization: '',
  bin_iin: '',
})
const selectedCompany = ref(null)
const editComment = ref('')
const editIsActive = ref(true)
const editExpiresAt = ref('')
const initialExpiresAt = ref('')
const selectedRenewPreset = ref(null)
const syncBinToCompany = ref(true)

const ctoOptions = ref([])
const ofdOptions = ref([])
const statusOptions = ['Готова к работе', 'Заблокирована', 'Приостановлена']

const companySearchQuery = ref('')
const companyResults = ref([])
let searchTimeout = null

const loadDirectoryOptions = async () => {
  try {
    const [ctoRes, ofdRes] = await Promise.all([
      webkassaApi.getCtoList(),
      webkassaApi.getOfdList(),
    ])
    ctoOptions.value = ctoRes.data || []
    ofdOptions.value = ofdRes.data || []
  } catch (e) {
    // Non-critical, user can still type custom values
  }
}

const initFormState = () => {
  companySearchQuery.value = ''
  companyResults.value = []
  selectedRenewPreset.value = null
  syncBinToCompany.value = true
  showSameBinModal.value = false
  pendingSavePayload.value = null
  sameBinMatchData.value = { count: 0, bin_iin: '', samples: [] }

  const reg = props.register
  if (reg?.id) {
    form.value = {
      name: reg.name || '',
      serial_number: reg.serial_number || '',
      login: reg.login || '',
      cto: reg.cto || '',
      status: reg.status || 'Готова к работе',
      ofd: reg.ofd || '',
      organization: reg.organization || '',
      bin_iin: reg.bin_iin || '',
    }
    initialLogin.value = (reg.login || '').trim()
    editComment.value = reg.comment || ''
    editIsActive.value = reg.is_active !== undefined ? reg.is_active : true
    const exp = reg.expires_at ? reg.expires_at.split('T')[0] : ''
    editExpiresAt.value = exp
    initialExpiresAt.value = exp

    if (reg.company) {
      selectedCompany.value = {
        id: reg.company,
        place_name: reg.company_place_name,
        company_name: reg.company_name,
        city: reg.company_city,
        software_type: reg.company_software_type,
        node_type: reg.company_node_type,
        bin: reg.company_bin,
      }
    } else {
      selectedCompany.value = null
    }
  } else {
    // Create mode
    const defComp = props.defaultCompany || null
    form.value = {
      name: defComp?.place_name || '',
      serial_number: '',
      login: '',
      cto: '',
      status: 'Готова к работе',
      ofd: '',
      organization: defComp?.company_name || '',
      bin_iin: defComp?.bin || '',
    }
    initialLogin.value = ''
    editComment.value = ''
    editIsActive.value = true
    editExpiresAt.value = ''
    initialExpiresAt.value = ''

    if (defComp?.id) {
      selectedCompany.value = {
        id: defComp.id,
        place_name: defComp.place_name,
        company_name: defComp.company_name,
        city: defComp.city,
        software_type: defComp.software_type,
        node_type: defComp.node_type,
        bin: defComp.bin,
      }
    } else {
      selectedCompany.value = null
    }
  }
}

const computedDaysRemaining = computed(() => {
  if (!editExpiresAt.value) return null
  const target = new Date(editExpiresAt.value)
  const today = new Date()
  target.setHours(0, 0, 0, 0)
  today.setHours(0, 0, 0, 0)
  return Math.round((target - today) / (1000 * 60 * 60 * 24))
})

const computedDaysRemainingText = computed(() => {
  if (computedDaysRemaining.value === null) return ''
  return `(${formatDaysRemaining(computedDaysRemaining.value)})`
})

const computedExpirationClass = computed(() => {
  const days = computedDaysRemaining.value
  if (days === null || days === undefined) return 'text-slate-500'
  if (days < 0) return 'text-rose-600 dark:text-rose-400 font-bold'
  if (days <= 3) return 'text-orange-600 dark:text-orange-400 font-bold'
  if (days <= 7) return 'text-amber-600 dark:text-amber-400 font-semibold'
  if (days <= 30) return 'text-blue-600 dark:text-blue-400'
  return 'text-emerald-600 dark:text-emerald-400'
})

const addMonthsToDate = (dateStrOrObj, months) => {
  let d
  if (typeof dateStrOrObj === 'string' && dateStrOrObj) {
    const parts = dateStrOrObj.split('-').map(Number)
    d = new Date(parts[0], parts[1] - 1, parts[2])
  } else {
    d = new Date()
  }

  if (isNaN(d.getTime())) {
    d = new Date()
  }

  const currentDay = d.getDate()
  d.setMonth(d.getMonth() + months)

  // Handle month day overflow (e.g. 31 Jan + 1 month -> 28 Feb)
  if (d.getDate() !== currentDay) {
    d.setDate(0)
  }

  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

const applyQuickRenew = (months) => {
  const now = new Date()
  const todayStr = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`

  let baseStr = initialExpiresAt.value
  if (!baseStr || baseStr < todayStr) {
    baseStr = todayStr
  }

  if (selectedRenewPreset.value === months) {
    editExpiresAt.value = addMonthsToDate(editExpiresAt.value || baseStr, months)
  } else {
    selectedRenewPreset.value = months
    editExpiresAt.value = addMonthsToDate(baseStr, months)
  }
}

const resetExpiresAt = () => {
  editExpiresAt.value = initialExpiresAt.value
  selectedRenewPreset.value = null
}

const onSearchCompanies = () => {
  clearTimeout(searchTimeout)
  const q = companySearchQuery.value.trim()
  if (!q) {
    companyResults.value = []
    return
  }
  searchTimeout = setTimeout(async () => {
    try {
      const res = await companiesApi.getCompanies({ search: q, page_size: 10 })
      companyResults.value = res.data?.results || res.data || []
    } catch (e) {
      console.error('Ошибка поиска заведений:', e)
    }
  }, 300)
}

const selectCompany = (c) => {
  selectedCompany.value = c
  companySearchQuery.value = ''
  companyResults.value = []

  // In create mode, conveniently prefill empty org/BIN/name fields from selected company
  if (!isEditMode.value) {
    if (!form.value.organization.trim() && c.company_name) {
      form.value.organization = c.company_name
    }
    if (!form.value.bin_iin.trim() && c.bin) {
      form.value.bin_iin = c.bin
    }
    if (!form.value.name.trim() && c.place_name) {
      form.value.name = c.place_name
    }
  }
}

const unlinkCompany = () => {
  selectedCompany.value = null
}

const extractErrorMessage = (err) => {
  const data = err?.response?.data
  if (!data) return err?.message || 'Не удалось сохранить кассу'
  if (typeof data === 'string') return data
  if (data.detail) return data.detail
  if (data.error) return data.error
  const parts = []
  for (const [k, v] of Object.entries(data)) {
    const valStr = Array.isArray(v) ? v.join(', ') : String(v)
    parts.push(valStr)
  }
  return parts.join(' • ') || 'Не удалось сохранить кассу'
}

const pluralizeRegisters = (n) => {
  const abs = Math.abs(Number(n) || 0) % 100
  const mod10 = abs % 10
  if (abs > 10 && abs < 20) return 'записей'
  if (mod10 === 1) return 'запись'
  if (mod10 >= 2 && mod10 <= 4) return 'записи'
  return 'записей'
}

const cancelSameBinModal = () => {
  showSameBinModal.value = false
  pendingSavePayload.value = null
}

const confirmSameBinApply = async (applyToSameBin) => {
  const payload = pendingSavePayload.value
  if (!payload) {
    showSameBinModal.value = false
    return
  }
  await executeSave(payload, applyToSameBin)
}

const saveChanges = async () => {
  const name = form.value.name.trim()
  const serial = form.value.serial_number.trim()

  if (!name) {
    toast.add({ severity: 'warn', summary: 'Проверка полей', detail: 'Укажите название кассы', life: 3000 })
    return
  }
  if (!serial) {
    toast.add({ severity: 'warn', summary: 'Проверка полей', detail: 'Укажите заводской (SWK) номер кассы', life: 3000 })
    return
  }

  const payload = {
    name,
    serial_number: serial,
    login: (form.value.login || '').trim(),
    cto: (form.value.cto || '').trim(),
    status: (form.value.status || '').trim() || 'Готова к работе',
    ofd: (form.value.ofd || '').trim(),
    organization: (form.value.organization || '').trim(),
    bin_iin: (form.value.bin_iin || '').trim(),
    company: selectedCompany.value ? selectedCompany.value.id : null,
    comment: editComment.value.trim(),
    is_active: editIsActive.value,
    expires_at: editExpiresAt.value ? editExpiresAt.value : null,
  }

  // Если введён или изменён логин и указан БИН/ИИН — проверяем кассы с аналогичным БИН
  const loginEnteredOrChanged = payload.login && (!isEditMode.value || payload.login !== initialLogin.value)
  if (loginEnteredOrChanged && payload.bin_iin) {
    checkingSameBin.value = true
    try {
      const checkRes = await webkassaApi.getSameBinMatches({
        bin_iin: payload.bin_iin,
        exclude_id: isEditMode.value ? props.register.id : undefined,
        login: payload.login,
      })
      if (checkRes.data?.count > 0) {
        sameBinMatchData.value = checkRes.data
        pendingSavePayload.value = payload
        showSameBinModal.value = true
        return
      }
    } catch (e) {
      console.warn('Не удалось проверить совпадения по БИН:', e)
    } finally {
      checkingSameBin.value = false
    }
  }

  await executeSave(payload, false)
}

const executeSave = async (payload, applyToSameBin = false) => {
  saving.value = true
  try {
    const requestPayload = {
      ...payload,
      apply_login_to_same_bin: Boolean(applyToSameBin),
    }

    let res
    if (isEditMode.value) {
      res = await webkassaApi.updateRegister(props.register.id, requestPayload)
    } else {
      res = await webkassaApi.createRegister(requestPayload)
    }

    // Если запрошена синхронизация БИН в карточку заведения
    const cleanBin = payload.bin_iin
    if (
      syncBinToCompany.value &&
      selectedCompany.value &&
      cleanBin &&
      selectedCompany.value.bin !== cleanBin
    ) {
      try {
        await companiesApi.updateCompany(selectedCompany.value.id, {
          bin: cleanBin,
        })
      } catch (e) {
        console.warn('Не удалось обновить БИН в компании:', e)
      }
    }

    const updatedExtra = res?.data?.same_bin_updated_count || 0
    const baseDetail = isEditMode.value
      ? 'Данные кассы успешно обновлены'
      : `Касса «${payload.serial_number}» добавлена в реестр WebKassa`
    const extraDetail = applyToSameBin && updatedExtra > 0
      ? ` • Логин «${payload.login}» также заполнен ещё для ${updatedExtra} ${pluralizeRegisters(updatedExtra)} с БИН ${payload.bin_iin}`
      : ''

    toast.add({
      severity: 'success',
      summary: isEditMode.value ? 'Сохранено' : 'Касса создана',
      detail: baseDetail + extraDetail,
      life: updatedExtra > 0 ? 4500 : 2500,
    })

    showSameBinModal.value = false
    pendingSavePayload.value = null
    emit('saved')
    emit('update:visible', false)
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'Ошибка сохранения',
      detail: extractErrorMessage(err),
      life: 4000,
    })
  } finally {
    saving.value = false
  }
}

watch(
  () => [props.visible, props.register, props.defaultCompany],
  ([isOpen]) => {
    if (isOpen) {
      initFormState()
      loadDirectoryOptions()
    }
  },
  { immediate: true }
)
</script>
