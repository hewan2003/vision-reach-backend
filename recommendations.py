def dr_recommendation(dr_class: int) -> str:
    if dr_class >= 3:  # covers old dr_class == 3 and dr_class >= 4 branches (identical outcome)
        return "Urgent ophthalmology referral"
    if dr_class == 2:
        return "Ophthalmology referral recommended"
    if dr_class == 1:
        return "Routine follow-up recommended"
    return "Routine screening"


def glaucoma_recommendation(glaucoma_class: int) -> str:
    if glaucoma_class == 1:
        return "Urgent ophthalmology referral"
    return "Routine screening"
