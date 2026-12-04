export type Laterality = 'left' | 'right'
export type Modality = 'b_mode' | 'color_doppler' | 'spectral_doppler'
export type Angle = 0 | 90 | 180

export interface StudyImage {
  id: number
  study_id: number
  angle: Angle
  modality: Modality
  created_at: string
}

export type Image = StudyImage

export type Patency = 'patent' | 'occluded' | 'not_assessable'
export type Quality = 'adequate' | 'limited' | 'inadequate'

export interface MeasurementValues {
  diameter_mm: number | null
  velocity_cm_s: number | null
  patency: Patency | null
  quality: Quality | null
  notes: string | null
}

export interface Measurement extends MeasurementValues {
  id: number
  angle: Angle
  updated_at: string
}

export type EvaluationStatus = 'criteria_met' | 'criteria_not_met' | 'not_evaluable'
export type ReviewStatus = 'pending' | 'confirmed' | 'corrected' | 'outdated'
export type Criterion = 'met' | 'not_met' | 'not_evaluable'

export interface Evaluation {
  id: number
  study_id: number
  subject_code: string
  laterality: Laterality
  diameter_0_mm: number | null
  diameter_180_mm: number | null
  velocity_180_cm_s: number | null
  compression_pct: number | null
  criteria_met: boolean
  status: EvaluationStatus
  diameter_criterion: Criterion | null
  velocity_criterion: Criterion | null
  reasons: string[]
  rule_version: string
  review_status: ReviewStatus
  review_notes: string | null
  reviewed_at: string | null
  measurements_snapshot: Record<string, MeasurementValues | null>
  created_at: string
}

export interface Study {
  id: number
  subject_code: string
  laterality: Laterality
  created_at: string
  latest_evaluation_status: string | null
  images: StudyImage[]
  measurements: Measurement[]
}

export interface StudyCreate {
  subject_code: string
  laterality: Laterality
}
