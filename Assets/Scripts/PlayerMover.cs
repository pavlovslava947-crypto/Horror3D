using UnityEngine;
using UnityEngine.InputSystem;

public class PlayerMover : MonoBehaviour
{

    [SerializeField] private InputActionReference _moveAction;
    [SerializeField] private Animator _animator;
    [SerializeField] private Rigidbody _rb;
    [SerializeField] private float _movementSpeed = 5f;
    [SerializeField] private AudioSource _playerSource;
    [SerializeField] private AudioClip[] _serfaces;

    private Vector2 _moveDir;
    private bool _isMoving;
    private AudioClip _currentClip;

    void OnEnable()
    {
        _moveAction.action.Enable();

        _moveAction.action.performed += OnPerformed;
        _moveAction.action.canceled += OnCancel;
    }

    private void OnDisable()
    {
        _moveAction.action.Disable();

        _moveAction.action.performed -= OnPerformed;
        _moveAction.action.canceled -= OnCancel;
    }


    void Update()
    {
        if (!_isMoving) return;

        _moveDir = _moveAction.action.ReadValue<Vector2>();
    }

    private void OnCollisionEnter(Collision collision)
    {
        _currentClip = (collision.collider.CompareTag("Snow")) ? _serfaces[0] : _serfaces[1];
    }

    private void OnPerformed(InputAction.CallbackContext context)
    {
        _isMoving = true;

        _animator.SetFloat("Speed", _movementSpeed);
    }

    private void OnCancel(InputAction.CallbackContext context)
    {
        _isMoving = false;
        _rb.linearVelocity = new Vector3(_rb.linearVelocity.x, 0f, _rb.linearVelocity.y);

        _animator.SetFloat("Speed", 0f);
    }

    public void PlaySteps()
    {
        _playerSource.PlayOneShot(_currentClip);
        _playerSource.pitch = Random.Range(0.7f, 1.4f);
    }

    private void FixedUpdate()
    {
        if (!_isMoving) return;

        Vector3 forward = transform.forward;
        Vector3 right = transform.right;

        forward.y = 0f;
        right.y = 0f;

        forward.Normalize();
        right.Normalize();

        Vector3 dir = forward * _moveDir.y + right * _moveDir.x;
        if (dir.sqrMagnitude > 1f) dir.Normalize();

        _rb.linearVelocity = new Vector3(dir.x * _movementSpeed, _rb.linearVelocity.y, dir.z * _movementSpeed);
    }
}
