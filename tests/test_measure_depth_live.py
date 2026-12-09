import cv2

from src.vision.stereo_camera import StereoCamera
from src.vision.measure_depth import StereoDepthEstimator


def main():
    estimator = StereoDepthEstimator()

    camera = StereoCamera()

    try:
        while True:
            left, right = camera.read()

            result = estimator.compute(left, right)

            depth = result["depth_map"]
            disparity = result["disparity"]

            center = (
                left.shape[1] // 2,
                left.shape[0] // 2
            )

            x, y = center

            depth_value = depth[y, x]

            if depth_value == depth_value:
                text = "Depth: {:.1f} cm".format(
                    depth_value * 100
                )
            else:
                text = "Depth: Invalid"

            cv2.putText(
                result["left_rectified"],
                text,
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            disparity_view = (
                estimator.create_disparity_visualization(
                    disparity
                )
            )

            cv2.imshow(
                "Rectified Left",
                result["left_rectified"]
            )

            cv2.imshow(
                "Disparity",
                disparity_view
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()