using UnityEngine;
using UnityEngine.InputSystem;

public class DoorSystem : MonoBehaviour
{
    [SerializeField] private AudioClip _openClip;
    [SerializeField] private AudioClip _closeClip;
    [SerializeField] private AudioSource _doorSource;
    [SerializeField] private InputActionReference _openAct;
    [SerializeField] private float _openSpeed = 5f;
    [SerializeField] private float _closeSpeed = 5f;
    [SerializeField] private float _minAngle = 0f;
    [SerializeField] private float _maxAngle = 90f;

    private Transform _door;
    private bool _isOpen;
    private float _startAngleY;
    private float _currentAngleY;

    private void OnEnable()
    {
        _openAct.action.Enable();
        _openAct.action.performed += TryOpen;
    }

    private void OnDisable()
    {
        _openAct.action.performed -= TryOpen;
        _openAct.action.Disable();
    }

    private void Update()
    {
        if (_door == null) return;

        float targetAngle = _isOpen ? _maxAngle : _minAngle;
        float speed = _isOpen ? _openSpeed : _closeSpeed;

        _currentAngleY = Mathf.Lerp(_currentAngleY, targetAngle, speed * Time.deltaTime);
        _currentAngleY = Mathf.Clamp(_currentAngleY, _minAngle, _maxAngle);

        Quaternion targetRot = Quaternion.Euler(0f, _startAngleY + _currentAngleY, 0f);
        _door.localRotation = Quaternion.Lerp(_door.localRotation, targetRot, speed * Time.deltaTime);
    }

    private void OnTriggerEnter(Collider other)
    {
        if (other.CompareTag("Interactive"))
        {
            if (_door == other.transform) return;

            _door = other.transform;
            _startAngleY = _door.localEulerAngles.y;
            _currentAngleY = 0f;
            _isOpen = false;
        }
    }

    private void TryOpen(InputAction.CallbackContext context)
    {
        if (_door == null) return;

        if (Vector3.Distance(transform.position, _door.position) <= 2.3f)
        {
            _isOpen = !_isOpen;

            AudioClip targetClip = _isOpen? _closeClip : _openClip;

            _doorSource.clip = targetClip;
            _doorSource.Play();
        }
    }
}
