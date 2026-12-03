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

export interface Measurement {
  id: number
  angle: Angle
  diameter_mm: number | null
  velocity_cm_s: number | null
  patency: string | null
  quality: string | null
  notes: string | null
  updated_at: string
}

export interface Evaluation {
  id: number
  study_id: number
  status: string
  review_status: string
  rule_version: string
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
