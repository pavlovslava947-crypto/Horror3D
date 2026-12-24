using UnityEngine;

public class CameraHeadBob : MonoBehaviour
{
    [SerializeField] private Rigidbody _rb;
    [SerializeField] private float _bobFurency = 10f;
    [SerializeField] private float _bobAmplitudeX = 0.03f;
    [SerializeField] private float _bobAmplitudeY = 0.03f;
    [SerializeField] private float _smoothReturn = 10f;
    [SerializeField] private float _minSpeedThreshold = 0.1f;

    private Vector3 _initialCameraPos;
    private float _timer;

    private void Start()
    {
        _initialCameraPos = transform.localPosition;
    }

    private void Update()
    {
        Vector3 horizontalVelocity = new Vector3(_rb.linearVelocity.x, 0f, _rb.linearVelocity.z);
        float speed = horizontalVelocity.magnitude;

        if(speed < _minSpeedThreshold)
        {
            _timer += Time.deltaTime * _bobFurency * (speed / 5);

            float offsetY = Mathf.Sin(_timer * 2f) * _bobAmplitudeY;
            float offsetX = Mathf.Cos(_timer) * _bobAmplitudeX;

            Vector3 targetPos = _initialCameraPos + new Vector3(offsetX, offsetY, 0f);
            transform.localPosition = Vector3.Lerp(transform.localPosition, targetPos, Time.deltaTime * _smoothReturn);
        }

        else
        {
            _timer = 0f;
            transform.localPosition = Vector3.Lerp(transform.localPosition, _initialCameraPos, Time.deltaTime * _smoothReturn);
        }
    }

}
