from flask import request


OWNER_ID = "11111111-1111-4111-8111-111111111111"
RENTER_ID = "22222222-2222-4222-8222-222222222222"
OTHER_USER_ID = "33333333-3333-4333-8333-333333333333"
ADDITIONAL_OWNER_IDS = (
    "44444444-4444-4444-8444-444444444444",
    "55555555-5555-4555-8555-555555555555",
    "66666666-6666-4666-8666-666666666666",
    "77777777-7777-4777-8777-777777777777",
    "88888888-8888-4888-8888-888888888888",
)

DEMO_TOKENS = {
    "owner-demo-token": OWNER_ID,
    "owner-2-demo-token": RENTER_ID,
    "owner-3-demo-token": OTHER_USER_ID,
    "renter-demo-token": RENTER_ID,
    "other-demo-token": OTHER_USER_ID,
    **{
        f"owner-{index}-demo-token": user_id
        for index, user_id in enumerate(ADDITIONAL_OWNER_IDS, start=4)
    },
}


def get_current_user():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ", 1)[1].strip()
    return DEMO_TOKENS.get(token)
