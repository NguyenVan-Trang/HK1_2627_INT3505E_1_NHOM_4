from uuid import UUID

from flask import Blueprint, jsonify, request

from flask_jwt_extended import get_jwt_identity, jwt_required
from backend.marketplace.modules.catalog.repository import (
    find_asset,
    list_active_assets,
)
from backend.marketplace.modules.catalog.images import (
    MAX_IMAGE_BYTES,
    MAX_IMAGES_PER_ITEM,
    ImageTooLarge,
    InvalidImage,
    read_upload,
)
from backend.marketplace.modules.catalog.service import (
    AssetNotFound,
    AssetOwnerMismatch,
    DemoUserNotSeeded,
    ImageLimitExceeded,
    ImageNotFound,
    add_asset_images,
    create_asset,
    deactivate_asset,
    delete_asset_image,
    update_asset,
)
from backend.marketplace.modules.catalog.validation import validate_item_payload


catalog_api = Blueprint("catalog", __name__, url_prefix="/api/v1")


def error_response(code, message, status):
    return jsonify({"code": code, "message": message}), status


def is_valid_uuid(value):
    try:
        UUID(value)
        return True
    except (ValueError, TypeError, AttributeError):
        return False


@catalog_api.route("/items", methods=["GET"])
def list_items():
    keyword = request.args.get("q", "").strip().casefold()
    category_name = request.args.get("category", "").strip().casefold()

    try:
        page = int(request.args.get("page", "1"))
        limit = int(request.args.get("limit", "10"))
    except ValueError:
        return error_response(
            "INVALID_QUERY_PARAMETER",
            "page and limit must be integers",
            400,
        )

    if page < 1:
        return error_response(
            "INVALID_QUERY_PARAMETER",
            "page must be at least 1",
            400,
        )
    if limit < 1 or limit > 100:
        return error_response(
            "INVALID_QUERY_PARAMETER",
            "limit must be between 1 and 100",
            400,
        )

    sort_by = request.args.get("sortBy")
    if sort_by is not None and sort_by not in ("pricePerDay", "createdAt"):
        return error_response(
            "INVALID_QUERY_PARAMETER",
            "sortBy must be pricePerDay or createdAt",
            400,
        )

    order = request.args.get("order", "asc")
    if order not in ("asc", "desc"):
        return error_response(
            "INVALID_QUERY_PARAMETER",
            "order must be asc or desc",
            400,
        )

    assets, total = list_active_assets(
        keyword=keyword,
        category_name=category_name,
        sort_by=sort_by,
        descending=order == "desc",
        offset=(page - 1) * limit,
        limit=limit,
    )

    return jsonify({
        "data": [asset.to_api_dict() for asset in assets],
        "meta": {"page": page, "limit": limit, "total": total},
    }), 200


@catalog_api.route("/items/<item_id>", methods=["GET"])
def get_item(item_id):
    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID",
            "itemId must be a valid UUID",
            400,
        )

    asset = find_asset(item_id)
    if asset is None or asset.status != "ACTIVE":
        return error_response("ITEM_NOT_FOUND", "Item not found", 404)

    return jsonify({"data": asset.to_api_dict()}), 200


@catalog_api.route("/items", methods=["POST"])
@jwt_required()
def create_item():
    owner_id = get_jwt_identity()
    if owner_id is None:
        return error_response(
            "UNAUTHORIZED",
            "A valid Bearer token is required",
            401,
        )

    data = request.get_json(silent=True)
    validation_error = validate_item_payload(
        data,
        required_fields=("name", "category", "pricePerDay"),
        allow_status=False,
    )
    if validation_error:
        return error_response("INVALID_ITEM_DATA", validation_error, 400)

    try:
        asset = create_asset(owner_id, data)
    except DemoUserNotSeeded:
        return error_response(
            "UNAUTHORIZED",
            "Demo account is not present in the database; run seed-data",
            401,
        )

    return jsonify({"data": asset.to_api_dict()}), 201


@catalog_api.route("/items/<item_id>", methods=["PATCH"])
@jwt_required()
def update_item(item_id):
    owner_id = get_jwt_identity()

    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID",
            "itemId must be a valid UUID",
            400,
        )
    
    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID",
            "itemId must be a valid UUID",
            400,
        )

    data = request.get_json(silent=True)
    validation_error = validate_item_payload(data)
    if validation_error:
        return error_response("INVALID_ITEM_DATA", validation_error, 400)

    try:
        asset = update_asset(item_id, owner_id, data)
    except AssetNotFound:
        return error_response("ITEM_NOT_FOUND", "Item not found", 404)
    except AssetOwnerMismatch:
        return error_response(
            "FORBIDDEN",
            "Only the item owner can update this item",
            403,
        )

    return jsonify({"data": asset.to_api_dict()}), 200


@catalog_api.route("/items/<item_id>", methods=["DELETE"])
@jwt_required()
def delete_item(item_id):
    owner_id = get_jwt_identity()

    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID",
            "itemId must be a valid UUID",
            400,
        )

    try:
        deactivate_asset(item_id, owner_id)
    except AssetNotFound:
        return error_response("ITEM_NOT_FOUND", "Item not found", 404)
    except AssetOwnerMismatch:
        return error_response(
            "FORBIDDEN",
            "Only the item owner can deactivate this item",
            403,
        )

    return "", 204


def _image_limit_error():
    return error_response(
        "IMAGE_LIMIT_EXCEEDED",
        f"An item can have at most {MAX_IMAGES_PER_ITEM} images",
        409,
    )


@catalog_api.route("/items/<item_id>/images", methods=["POST"])
@jwt_required()
def upload_item_images(item_id):
    owner_id = get_jwt_identity()

    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID",
            "itemId must be a valid UUID",
            400,
        )

    files = [f for f in request.files.getlist("images") if f.filename]
    if not files:
        return error_response(
            "NO_IMAGES",
            "Send one or more files in the 'images' field of a "
            "multipart/form-data body",
            400,
        )
    if len(files) > MAX_IMAGES_PER_ITEM:
        return _image_limit_error()

    uploads = []
    for file_storage in files:
        try:
            uploads.append(read_upload(file_storage))
        except InvalidImage:
            return error_response(
                "INVALID_IMAGE",
                f"{file_storage.filename}: only JPEG, PNG and WebP images "
                "are accepted",
                400,
            )
        except ImageTooLarge:
            return error_response(
                "IMAGE_TOO_LARGE",
                f"{file_storage.filename}: each image must be at most "
                f"{MAX_IMAGE_BYTES // (1024 * 1024)} MB",
                413,
            )

    try:
        images = add_asset_images(item_id, owner_id, uploads)
    except AssetNotFound:
        return error_response("ITEM_NOT_FOUND", "Item not found", 404)
    except AssetOwnerMismatch:
        return error_response(
            "FORBIDDEN",
            "Only the item owner can add images",
            403,
        )
    except ImageLimitExceeded:
        return _image_limit_error()

    return jsonify({"data": [image.to_api_dict() for image in images]}), 201


@catalog_api.route("/items/<item_id>/images/<image_id>", methods=["DELETE"])
@jwt_required()
def delete_item_image(item_id, image_id):
    owner_id = get_jwt_identity()

    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID",
            "itemId must be a valid UUID",
            400,
        )
    if not is_valid_uuid(image_id):
        return error_response(
            "INVALID_IMAGE_ID",
            "imageId must be a valid UUID",
            400,
        )

    try:
        delete_asset_image(item_id, image_id, owner_id)
    except AssetNotFound:
        return error_response("ITEM_NOT_FOUND", "Item not found", 404)
    except AssetOwnerMismatch:
        return error_response(
            "FORBIDDEN",
            "Only the item owner can delete images",
            403,
        )
    except ImageNotFound:
        return error_response("IMAGE_NOT_FOUND", "Image not found", 404)

    return "", 204
