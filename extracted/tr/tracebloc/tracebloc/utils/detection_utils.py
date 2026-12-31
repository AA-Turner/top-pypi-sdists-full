from collections.abc import Iterable, Mapping, Sized
from typing import Any, cast

import torch
from torch.utils.data import DataLoader  # noqa: F401  # pyright: ignore[reportUnusedImport]
from torchvision import transforms as transforms  # pyright: ignore[reportMissingTypeStubs]

device = torch.device("cpu")

#: The user's YOLO model: typed only by its model file.
UserModel = Any
#: One box as a row of numbers: ``[class, score, x1, y1, x2, y2]`` and the like.
Box = list[float]


def convert_cellboxes(predictions: torch.Tensor, S: int = 7, C: int = 3) -> torch.Tensor:
    """
    Converts bounding boxes output from Yolo with
    an image split size of S into entire image ratios
    rather than relative to cell ratios. Tried to do this
    vectorized, but this resulted in quite difficult to read
    code... Use as a black box? Or implement a more intuitive,
    using 2 for loops iterating range(S) and convert them one
    by one, resulting in a slower but more readable implementation.
    """

    predictions = predictions.to("cpu")
    batch_size = predictions.shape[0]
    predictions = predictions.reshape(batch_size, 7, 7, C + 10)
    bboxes1 = predictions[..., C + 1 : C + 5]
    bboxes2 = predictions[..., C + 6 : C + 10]
    scores = torch.cat(
        (predictions[..., C].unsqueeze(0), predictions[..., C + 5].unsqueeze(0)), dim=0
    )
    best_box = scores.argmax(0).unsqueeze(-1)
    best_boxes = bboxes1 * (1 - best_box) + best_box * bboxes2
    cell_indices = torch.arange(7).repeat(batch_size, 7, 1).unsqueeze(-1)
    x = 1 / S * (best_boxes[..., :1] + cell_indices)
    y = 1 / S * (best_boxes[..., 1:2] + cell_indices.permute(0, 2, 1, 3))
    w_y = 1 / S * best_boxes[..., 2:4]
    converted_bboxes = torch.cat((x, y, w_y), dim=-1)
    predicted_class = predictions[..., :C].argmax(-1).unsqueeze(-1)
    best_confidence = torch.max(predictions[..., C], predictions[..., C + 5]).unsqueeze(
        -1
    )
    converted_preds = torch.cat(
        (predicted_class, best_confidence, converted_bboxes), dim=-1
    )

    return converted_preds


def cellboxes_to_boxes(out: torch.Tensor, S: int = 7, C: int = 4) -> list[list[Box]]:
    converted_pred = convert_cellboxes(out, C=C).reshape(out.shape[0], S * S, -1)
    converted_pred[..., 0] = converted_pred[..., 0].long()
    all_bboxes: list[list[Box]] = []

    for ex_idx in range(out.shape[0]):
        bboxes: list[Box] = []

        for bbox_idx in range(S * S):
            bboxes.append([x.item() for x in converted_pred[ex_idx, bbox_idx, :]])
        all_bboxes.append(bboxes)

    return all_bboxes


def intersection_over_union(
    boxes_preds: torch.Tensor, boxes_labels: torch.Tensor, box_format: str = "midpoint"
) -> torch.Tensor:  # pragma: no cover
    """
    Calculates intersection over union

    Parameters:
        boxes_preds (tensor): Predictions of Bounding Boxes (BATCH_SIZE, 4)
        boxes_labels (tensor): Correct labels of Bounding Boxes (BATCH_SIZE, 4)
        box_format (str): midpoint/corners, if boxes are (x,y,w,h) or (x1,y1,x2,y2) respectively.

    Returns:
        tensor: Intersection over union for all examples
    """
    # boxes_preds shape is (N, 4) where N is the number of bboxes
    # boxes_labels shape is (n, 4)

    if box_format == "midpoint":
        box1_x1 = boxes_preds[..., 0:1] - boxes_preds[..., 2:3] / 2
        box1_y1 = boxes_preds[..., 1:2] - boxes_preds[..., 3:4] / 2
        box1_x2 = boxes_preds[..., 0:1] + boxes_preds[..., 2:3] / 2
        box1_y2 = boxes_preds[..., 1:2] + boxes_preds[..., 3:4] / 2
        box2_x1 = boxes_labels[..., 0:1] - boxes_labels[..., 2:3] / 2
        box2_y1 = boxes_labels[..., 1:2] - boxes_labels[..., 3:4] / 2
        box2_x2 = boxes_labels[..., 0:1] + boxes_labels[..., 2:3] / 2
        box2_y2 = boxes_labels[..., 1:2] + boxes_labels[..., 3:4] / 2

    if box_format == "corners":
        box1_x1 = boxes_preds[..., 0:1]
        box1_y1 = boxes_preds[..., 1:2]
        box1_x2 = boxes_preds[..., 2:3]
        box1_y2 = boxes_preds[
            ..., 3:4
        ]  # Output tensor should be (N, 1). If we only use 3, we go to (N)
        box2_x1 = boxes_labels[..., 0:1]
        box2_y1 = boxes_labels[..., 1:2]
        box2_x2 = boxes_labels[..., 2:3]
        box2_y2 = boxes_labels[..., 3:4]

    # A box_format other than the two above leaves these unbound: it raises here.
    x1 = torch.max(box1_x1, box2_x1)  # pyright: ignore[reportPossiblyUnboundVariable]
    y1 = torch.max(box1_y1, box2_y1)  # pyright: ignore[reportPossiblyUnboundVariable]
    x2 = torch.min(box1_x2, box2_x2)  # pyright: ignore[reportPossiblyUnboundVariable]
    y2 = torch.min(box1_y2, box2_y2)  # pyright: ignore[reportPossiblyUnboundVariable]

    # .clamp(0) is for the case when they don't intersect. Since when they don't intersect, one of these will be
    # negative so that should become 0
    intersection = (x2 - x1).clamp(0) * (y2 - y1).clamp(0)

    box1_area = abs((box1_x2 - box1_x1) * (box1_y2 - box1_y1))  # pyright: ignore[reportPossiblyUnboundVariable, reportOperatorIssue, reportUnknownArgumentType]
    box2_area = abs((box2_x2 - box2_x1) * (box2_y2 - box2_y1))  # pyright: ignore[reportPossiblyUnboundVariable, reportOperatorIssue, reportUnknownArgumentType]

    return intersection / (box1_area + box2_area - intersection + 1e-6)


def non_max_suppression(
    bboxes: list[Box], iou_threshold: float, threshold: float, box_format: str = "corners"
) -> list[Box]:
    """
    Does Non Max Suppression given bboxes
    Parameters:
        bboxes (list): list of lists containing all bboxes with each bboxes
        specified as [class_pred, prob_score, x1, y1, x2, y2]
        iou_threshold (float): threshold where predicted bboxes is correct
        threshold (float): threshold to remove predicted bboxes (independent of IoU)
        box_format (str): "midpoint" or "corners" used to specify bboxes
    Returns:
        list: bboxes after performing NMS given a specific IoU threshold
    """

    assert type(bboxes) == list

    bboxes = [box for box in bboxes if box[1] > threshold]
    bboxes = sorted(bboxes, key=lambda x: x[1], reverse=True)
    bboxes_after_nms: list[Box] = []

    while bboxes:
        chosen_box = bboxes.pop(0)

        bboxes = [
            box
            for box in bboxes
            if box[0] != chosen_box[0]
            or intersection_over_union(
                torch.tensor(chosen_box[2:]),
                torch.tensor(box[2:]),
                box_format=box_format,
            )
            < iou_threshold
        ]

        bboxes_after_nms.append(chosen_box)

    return bboxes_after_nms


def get_bboxes(
    loader: Iterable[tuple[torch.Tensor, torch.Tensor]],
    model: UserModel,
    iou_threshold: float,
    threshold: float,
    box_format: str = "midpoint",
    device: torch.device = device,
    C: int = 4,
) -> tuple[list[Box], list[Box], list[Box]]:
    all_pred_boxes: list[Box] = []
    all_true_boxes: list[Box] = []
    # None until the first batch: an empty loader raises at bboxes[0] below.
    bboxes: Any = None

    # make sure model is in eval before get bboxes
    model.eval()
    train_idx = 0

    for _batch_idx, (x, labels) in enumerate(loader):
        x = x.to(device)
        labels = labels.to(device)

        predictions = model(x)

        batch_size = x.shape[0]
        true_bboxes = cellboxes_to_boxes(labels, C=C)
        bboxes = cellboxes_to_boxes(predictions, C=C)

        for idx in range(batch_size):
            nms_boxes = non_max_suppression(
                bboxes[idx],
                iou_threshold=iou_threshold,
                threshold=threshold,
                box_format=box_format,
            )

            # if batch_idx == 0 and idx == 0:
            #    plot_image(x[idx].permute(1,2,0).to("cpu"), nms_boxes)
            #    print(nms_boxes)

            for nms_box in nms_boxes:
                all_pred_boxes.append([train_idx] + nms_box)

            for box in true_bboxes[idx]:
                # many will get converted to 0 pred
                if box[1] > threshold:
                    all_true_boxes.append([train_idx] + box)

            train_idx += 1

    model.train()
    return all_pred_boxes, all_true_boxes, bboxes[0]


def _yolo_image_and_boxes(
    img: torch.Tensor, target: Mapping[str, Any], image_size: tuple[int, int]
) -> tuple[torch.Tensor, torch.Tensor]:
    """The sample's image resized to ``image_size``, and its boxes as YOLO rows
    ``[label, x_center, y_center, width, height]`` relative to the image."""
    bboxes: Any = target["boxes"]
    labels: Any = target["labels"]

    # torchvision ships no stubs: its transforms are typed Any here.
    image: Any = cast(Any, transforms.ToPILImage()(img)).resize(image_size)
    image = cast(Any, transforms.ToTensor()(image))

    rows: list[list[Any]] = []
    for box, label in zip(bboxes, labels, strict=True):
        x_center = ((box[0] + box[2]) / 2) / image_size[0]
        y_center = ((box[1] + box[3]) / 2) / image_size[1]
        width = (box[2] - box[0]) / image_size[0]
        height = (box[3] - box[1]) / image_size[1]
        rows.append([label, x_center, y_center, width, height])
    return image, torch.as_tensor(rows, dtype=torch.float32)


def _yolo_label_matrix(boxes: torch.Tensor, S: int, B: int, C: int) -> torch.Tensor:
    """The ``(S, S, C + 5 * B)`` target: per cell, the class one-hot, the
    objectness at ``C`` and the box relative to the cell at ``C + 1 : C + 5``,
    where ``convert_cellboxes`` reads it. One object per cell: the first box
    whose centre falls in it."""
    label_matrix = torch.zeros((S, S, C + 5 * B))
    for box in boxes:
        class_label, x, y, width, height = cast(list[float], box.tolist())  # pyright: ignore[reportUnknownMemberType]
        class_label = int(class_label)

        # The cell's row and column, and the centre relative to the cell.
        i, j = int(S * y), int(S * x)
        x_cell, y_cell = S * x - j, S * y - i
        # Relative to the cell, (width * image_width) / (image_width / S).
        width_cell, height_cell = width * S, height * S

        if label_matrix[i, j, C] == 0:
            label_matrix[i, j, C] = 1
            label_matrix[i, j, C + 1 : C + 5] = torch.tensor(
                [x_cell, y_cell, width_cell, height_cell]
            )
            label_matrix[i, j, class_label] = 1
    return label_matrix


def create_yolo_dataset(
    dataset: Iterable[tuple[torch.Tensor, Mapping[str, Any]]],
    classes: Sized,
    image_size: tuple[int, int],
    S: int,
    B: int,
) -> list[list[torch.Tensor]]:
    """Each sample of ``dataset`` as ``[image, label_matrix]`` for a YOLO model
    with an ``S`` x ``S`` grid and ``B`` boxes per cell."""
    yolo_dataset: list[list[torch.Tensor]] = []
    C = len(classes)
    for img, target in dataset:
        try:
            image, boxes = _yolo_image_and_boxes(img, target, image_size)
            label_matrix = _yolo_label_matrix(boxes, S, B, C)
        except (KeyError, TypeError, ValueError, IndexError, RuntimeError):
            # Skip a malformed sample: a missing key, a non-numeric value,
            # a box outside the label matrix or a tensor of the wrong shape.
            continue
        yolo_dataset.append([image, label_matrix])

    return yolo_dataset


def create_fasterrcnn_dataset(
    dataset: Iterable[tuple[torch.Tensor, Mapping[str, Any]]], image_size: tuple[int, int]
) -> list[tuple[torch.Tensor, dict[str, torch.Tensor]]]:
    fasterrcnn_dataset: list[tuple[torch.Tensor, dict[str, torch.Tensor]]] = []
    H, W = image_size
    for img, target in dataset:
        # 1) prep image
        pil: Any = cast(Any, transforms.ToPILImage()(img))
        pil = pil.resize((W, H))
        img_t: torch.Tensor = cast(Any, transforms.ToTensor()(pil))

        # 2) pull & sanitize boxes
        boxes = torch.tensor(target["boxes"], dtype=torch.float32)  # [N,4]
        # ensure x1<x2 and y1<y2
        x1 = torch.min(boxes[:, 0], boxes[:, 2])
        x2 = torch.max(boxes[:, 0], boxes[:, 2])
        y1 = torch.min(boxes[:, 1], boxes[:, 3])
        y2 = torch.max(boxes[:, 1], boxes[:, 3])
        boxes = torch.stack([x1, y1, x2, y2], dim=1)

        # if your boxes were normalized [0,1], convert to pixel coords:
        boxes[:, [0, 2]] *= W
        boxes[:, [1, 3]] *= H

        # clamp to image boundaries
        boxes[:, 0].clamp_(0, W - 1)
        boxes[:, 2].clamp_(0, W - 1)
        boxes[:, 1].clamp_(0, H - 1)
        boxes[:, 3].clamp_(0, H - 1)

        labels = torch.tensor(target["labels"], dtype=torch.int64)

        fasterrcnn_dataset.append((img_t, {"boxes": boxes, "labels": labels}))

    return fasterrcnn_dataset
