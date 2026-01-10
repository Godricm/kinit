import type { App } from 'vue'
import { Icon } from './Icon'
import { Permission } from './Permission'
import { BaseButton } from './Button'
import { DatasetCard, DatasetInfoCard } from './Dataset'
import { EmptyState, PageHeader, SearchToolbar, CardGrid } from './Common'
import { ProviderCard, NewProviderCard, AppCard, NewAppCard } from './LLM'

export const setupGlobCom = (app: App<Element>): void => {
  app.component('Icon', Icon)
  app.component('Permission', Permission)
  app.component('BaseButton', BaseButton)
  app.component('DatasetCard', DatasetCard)
  app.component('DatasetInfoCard', DatasetInfoCard)
  app.component('EmptyState', EmptyState)
  app.component('PageHeader', PageHeader)
  app.component('SearchToolbar', SearchToolbar)
  app.component('CardGrid', CardGrid)
  app.component('ProviderCard', ProviderCard)
  app.component('NewProviderCard', NewProviderCard)
  app.component('AppCard', AppCard)
  app.component('NewAppCard', NewAppCard)
}

export { DatasetCard, DatasetInfoCard, EmptyState, PageHeader, SearchToolbar, CardGrid }
export { ProviderCard, NewProviderCard, AppCard, NewAppCard }
